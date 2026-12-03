"""Read-only inspection of the prepared benchmark environment; no API requests."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import signal
import threading

PIPELINE = Path(__file__).resolve().parent


def inspect(root=None, guideline=None, runtime=True):
    import numpy as np

    root = Path(root or PIPELINE.parent).resolve()
    guideline = Path(guideline or root / 'guideline.txt')
    if not guideline.is_file():
        raise ValueError('The benchmark guideline file is missing.')
    expected_guideline = json.loads((PIPELINE / 'guideline_binding.json').read_text())['sha256']
    if hashlib.sha256(guideline.read_bytes()).hexdigest() != expected_guideline:
        raise ValueError('The guideline changed; review it before execution.')
    cases = json.loads((PIPELINE / 'cases.json').read_text())
    hashes = json.loads((PIPELINE / 'data_checksums.json').read_text())
    checked = []
    for case, spec in cases.items():
        for name, suffix in [('mesh', '.msh'), ('reference', '.npz')]:
            relative = spec[name]
            file = root / relative
            folder = file.parent
            if not file.is_file() or file.suffix != suffix:
                raise ValueError('Required benchmark input is unavailable: ' + relative)
            if any(p.is_dir() or p.suffix != suffix for p in folder.iterdir()):
                raise ValueError('Unexpected contents in data-only folder: ' + str(folder))
            if hashlib.sha256(file.read_bytes()).hexdigest() != hashes[relative]:
                raise ValueError('Input data changed: ' + relative)
        fields = spec['reference_fields']
        # Reference VTK files: one <field>.pvd with its .pvtu and single .vtu piece per field.
        vtu = root / spec['reference_vtu']
        wanted = sorted(f['name'] + suffix for f in fields for suffix in ['.pvd', '000000.pvtu', '_p0_000000.vtu'])
        if not vtu.is_dir() or sorted(p.name for p in vtu.iterdir()) != wanted:
            raise ValueError('Reference VTK files differ from the case metadata: ' + case)
        for name in wanted:
            relative = spec['reference_vtu'] + '/' + name
            if hashlib.sha256((vtu / name).read_bytes()).hexdigest() != hashes[relative]:
                raise ValueError('Input data changed: ' + relative)
        required = {f"f{f['index']}_{part}" for f in fields for part in ['points', 'values']}
        with np.load(root / spec['reference'], allow_pickle=False) as reference:
            if not required.issubset(reference.files):
                raise ValueError('Reference field keys differ from the case metadata: ' + case)
            for field in fields:
                points = reference[f"f{field['index']}_points"]
                values = reference[f"f{field['index']}_values"]
                components = int(np.prod(field['shape'])) if field['shape'] else 1
                if points.ndim != 2 or points.shape[1] != 3 or values.shape != (len(points), components):
                    raise ValueError('Reference field dimensions are invalid: ' + case)
                if not np.isfinite(points).all() or not np.isfinite(values).all():
                    raise ValueError('Reference arrays have nonfinite entries: ' + case)
        cards = PIPELINE / 'inputs/cases' / case / 'cards'
        card_fields = json.loads((cards / '2_function_space.json').read_text())['unknowns']
        if [(f['name'], f['shape'], f['quantity']) for f in card_fields] != [(f['name'], f['shape'], f['quantity']) for f in fields]:
            raise ValueError('Card fields and reference metadata differ: ' + case)
        checked.append(case)
    measured = {}
    if runtime:
        expected = json.loads((PIPELINE / 'runtime_fingerprint.json').read_text())
        for name in ['fenics-dolfinx', 'fenics-basix', 'fenics-ufl', 'fenics-ffcx',
                     'petsc4py', 'mpi4py', 'numpy', 'scipy', 'gmsh', 'openai']:
            measured[name] = importlib.metadata.version(name)
            if measured[name] != expected[name]:
                raise ValueError('Execution dependency differs from the prepared environment: ' + name)
        # Access the same user options that JIT compilation reads during Solve.
        # A configuration permission error must stop before any model call.
        from ffcx.options import get_options
        try:
            get_options()
        except PermissionError as error:
            raise ValueError('FFCx cannot read the current user configuration. Correct the process user/home environment before execution.') from error
        from mpi4py import MPI
        from petsc4py import PETSc
        if threading.current_thread() is threading.main_thread():
            # PETSc installs native signal handlers during import. Keep socket
            # and child-pipe failures recoverable by Python in the controller.
            signal.signal(signal.SIGPIPE, signal.SIG_IGN)
        if MPI.COMM_WORLD.size != 1 or not PETSc.Sys.hasExternalPackage('mumps'):
            raise ValueError('The solver needs a serial MPI process and PETSc with MUMPS.')
    return {'status': 'ready', 'cases': checked, 'runtime': measured,
            'mesh_and_reference_hashes_verified': True, 'api_requests_performed': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path)
    parser.add_argument('--guideline', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.root, args.guideline), ensure_ascii=False, indent=2))
    except Exception as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
