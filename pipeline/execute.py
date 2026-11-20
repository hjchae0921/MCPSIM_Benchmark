"""Explicitly execute the selected case and method; classify by reference agreement."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import sys
import time
import traceback
from zoneinfo import ZoneInfo

from engine.api import call, credentials, now, read, write
from engine.evaluate import compare, validate
from engine.export_fields import attach
from engine.render import code_text, render, repair_prompt
from engine.runtime import execute_stage
from engine.session import Session

PIPELINE = Path(__file__).resolve().parent
ROOT = PIPELINE.parent
STAGES = [
    ('mesh', '1_Mesh_Prompt.txt', '1_mesh.json'),
    ('function_space', '2_Functionspace_Prompt.txt', '2_function_space.json'),
    ('weak_form', '3_WeakForm_Prompt.txt', '3_weak_form.json'),
    ('boundary_conditions', '4_BC_Prompt.txt', '4_boundary_conditions.json'),
    ('solve', '5_Solve_Prompt.txt', '5_solve.json'),
]


def allocate(case, method, model_folder):
    if not model_folder or Path(model_folder).name != model_folder or model_folder in {'.', '..'}:
        raise ValueError('The model result folder must be a directory name.')
    parent = ROOT / 'results' / model_folder / method / case
    parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(parent, os.O_RDONLY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        while True:
            started = datetime.now(timezone.utc)
            stamp = started.astimezone(ZoneInfo('Asia/Seoul')).strftime('%Y_%m_%d_%H_%M_%S')
            if not any((base / stamp).exists() for base in [parent, parent / 'Success', parent / 'Fail']):
                folder = parent / stamp
                folder.mkdir()
                return folder, started
            time.sleep(0.05)
    finally:
        os.close(descriptor)


def postprocess(folder, case, method, config, sources, session, max_repairs):
    post = folder / 'postprocess'
    post.mkdir()
    card = read(PIPELINE / 'inputs/cases' / case / 'cards/2_function_space.json')
    system = (PIPELINE / 'inputs/templates/6_Postprocess_Prompt.txt').read_text()
    context = (PIPELINE / 'inputs/contexts' / method / 'postprocess.txt').read_text()
    previous = '\n\n'.join(f'# Accepted stage {i + 1}\n' + file.read_text() for i, file in enumerate(sources))
    original = '## Card\n' + json.dumps(card, ensure_ascii=False) + '\n'
    if context:
        original += '## API reference material (DOLFINx 0.10 API)\n' + context + '\n'
    original += '## Previously executed code\n```python\n' + previous + '\n```'
    (post / 'initial_prompt.txt').write_text(system + '\n\n' + original)
    write(post / 'card.json', card)
    attach(session, card['unknowns'])
    current = original
    for attempt in range(max_repairs + 1):
        path = post / f'attempt_{attempt:02d}'
        path.mkdir()
        (path / 'prompt.txt').write_text(current)
        response = call(config, [{'role': 'system', 'content': system},
                                 {'role': 'user', 'content': current}], path)
        code = code_text(response)
        file = path / 'code.py'
        file.write_text(code)
        if not code.strip():
            return {'status': 'postprocess_empty_response', 'reference_status': None}
        execution = session.execute(file, path / 'output', path / 'execution.json')
        error = execution.get('error')
        if not error:
            try:
                validate(path / 'output', card['unknowns'])
            except Exception:
                error = traceback.format_exc()
        if error:
            diagnostic = {'kind': 'postprocess_runtime_or_export_error', 'stage': 'postprocess', 'diagnostic': error}
            write(path / 'repair_feedback.json', diagnostic)
            if attempt == max_repairs:
                return {'status': 'postprocess_failed', 'reference_status': None, 'error': error}
            current = repair_prompt(original, code, diagnostic)
            continue
        spec = read(PIPELINE / 'cases.json')[case]
        assessment = compare(path / 'output', card['unknowns'], ROOT / spec['reference'],
                             spec['reference_fields'], nonlinear=spec['nonlinear'])
        write(post / 'reference_assessment.json', assessment)
        return {'status': 'export_success', 'reference_status': assessment['status'],
                'same_process': execution['pid'] == session.ready['pid'],
                'output': str((path / 'output').relative_to(folder))}
    raise AssertionError('Postprocessing did not produce a terminal result.')


def execute(case, method, model, max_repairs=5):
    from check import inspect

    inspect()
    config = read(PIPELINE / 'models.json')[model]
    if not credentials(config['transport']):
        raise ValueError('Set the selected provider key in api_keys or in its environment variable.')
    model_folder = config['result_folder']
    folder, started = allocate(case, method, model_folder)
    metadata = {'case': case, 'method': method, 'model': model,
                'model_folder': model_folder,
                'started_at': started.isoformat(), 'experiment_timestamp': folder.name,
                'model_config': config, 'max_repairs_per_stage': max_repairs}
    write(folder / 'metadata.json', metadata)
    sources, prefix, session = [], '', None
    result = {'status': 'not_started', 'reference_status': None}
    stage = None
    try:
        for number, (stage, template_file, card_file) in enumerate(STAGES, 1):
            path = folder / f'{number}_{stage}'
            path.mkdir()
            card = read(PIPELINE / 'inputs/cases' / case / 'cards' / card_file)
            if stage == 'mesh':
                card['mesh']['path'] = str(ROOT / read(PIPELINE / 'cases.json')[case]['mesh'])
            graph = (PIPELINE / 'inputs/contexts' / method / (stage + '.txt')).read_text()
            template = (PIPELINE / 'inputs/templates' / template_file).read_text()
            system, original, full = render(template, card, graph, prefix)
            (path / 'initial_prompt.txt').write_text(full)
            write(path / 'card.json', card)
            current = original
            for attempt in range(max_repairs + 1):
                attempt_path = path / f'attempt_{attempt:02d}'
                attempt_path.mkdir()
                write(folder / 'state.json', {'status': 'generating', 'stage': stage, 'attempt': attempt, 'updated_at': now()})
                (attempt_path / 'prompt.txt').write_text(current)
                response = call(config, [{'role': 'system', 'content': system},
                                         {'role': 'user', 'content': current}], attempt_path)
                code = code_text(response)
                source = attempt_path / 'code.py'
                source.write_text(code)
                if not code.strip():
                    result = {'status': 'output_limit' if (response.get('choices') or [{}])[0].get('finish_reason') == 'length'
                              else 'empty_response', 'reference_status': None, 'stage': stage}
                    return result
                write(folder / 'state.json', {'status': 'executing', 'stage': stage, 'attempt': attempt, 'updated_at': now()})
                execution = attempt_path / 'execution'
                execution.mkdir()
                timeout = 3600 if read(PIPELINE / 'cases.json')[case]['nonlinear'] else 1200
                if stage == 'solve':
                    try:
                        session = Session([*sources, source], execution / 'retained',
                                          python=sys.executable, replay_timeout=timeout)
                        validation = {'runtime_pass': True, 'error': None, 'process_retained_for_postprocess': True}
                    except Exception:
                        session = None
                        validation = {'runtime_pass': False, 'error': traceback.format_exc()}
                    write(execution / 'validation.json', validation)
                else:
                    validation = execute_stage(source, prefix, execution, python=sys.executable, timeout=timeout, stage=stage)
                if validation['runtime_pass']:
                    sources.append(source)
                    prefix += f'\n# Stage {number}: {stage}\n' + code
                    write(path / 'accepted.json', {'attempt': attempt, 'source_relative': str(source.relative_to(folder))})
                    (folder / 'cumulative_code.py').write_text(prefix)
                    break
                diagnostic = {'kind': 'runtime_error', 'stage': stage, 'diagnostic': validation['error']}
                write(attempt_path / 'repair_feedback.json', diagnostic)
                if attempt == max_repairs:
                    result = {'status': 'execution_failed', 'stage': stage, 'reference_status': None, 'error': validation['error']}
                    return result
                current = repair_prompt(original, code, diagnostic)
        result = postprocess(folder, case, method, config, sources, session, max_repairs)
        return result
    except BaseException as error:
        key = credentials(config['transport'])
        detail = traceback.format_exc()
        if key:
            detail = detail.replace(key, '[REDACTED]')
        result = {'status': 'interrupted' if isinstance(error, (KeyboardInterrupt, SystemExit)) else 'pipeline_error',
                  'reference_status': None, 'stage': stage, 'error': detail}
        return result
    finally:
        if session is not None:
            try:
                session.close()
            except Exception:
                (folder / 'process_cleanup.log').write_text(traceback.format_exc())
        result = {**metadata, **result, 'finished_at': now()}
        outcome = 'Success' if result.get('reference_status') == 'matched' else 'Fail'
        result['outcome'] = outcome
        write(folder / 'result.json', result)
        destination = folder.parent / outcome / folder.name
        destination.parent.mkdir(exist_ok=True)
        folder.rename(destination)
        print(json.dumps({'directory': str(destination), 'outcome': outcome,
                          'reference_status': result.get('reference_status')}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', required=True, choices=list(read(PIPELINE / 'cases.json')))
    parser.add_argument('--method', required=True, choices=['Card', 'RAG', 'KG'])
    parser.add_argument('--model', required=True, choices=list(read(PIPELINE / 'models.json')))
    parser.add_argument('--max-repairs', type=int, default=5)
    args = parser.parse_args()
    if args.max_repairs < 0:
        parser.error('Repair allowance must be nonnegative.')
    result = execute(args.case, args.method, args.model, args.max_repairs)
    raise SystemExit(0 if result.get('reference_status') == 'matched' else 1)
