"""Register an explicit provider/model configuration without contacting an API."""
import argparse
import json
from pathlib import Path


def configure(model_id, folder, transport, max_output_tokens, reasoning='low', temperature=None):
    if not model_id or not folder or Path(folder).name != folder or folder in {'.', '..'}:
        raise ValueError('Specify a model ID and a result directory name.')
    if max_output_tokens <= 0:
        raise ValueError('The output token limit must be positive.')
    config = {'model': model_id, 'result_folder': folder, 'transport': transport,
              'temperature': temperature, 'reasoning': {'effort': reasoning},
              'max_output_tokens': max_output_tokens}
    if transport == 'openrouter':
        config['provider'] = {'require_parameters': True, 'allow_fallbacks': True}
    path = Path(__file__).resolve().with_name('models.json')
    models = json.loads(path.read_text())
    if model_id in models:
        raise ValueError('This model already has a configuration; review models.json before changing it.')
    if any(item['result_folder'] == folder for item in models.values()):
        raise ValueError('A different model already uses this result folder.')
    models[model_id] = config
    temporary = path.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(models, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(path)
    return config


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--id', required=True, dest='model_id')
    parser.add_argument('--folder', required=True)
    parser.add_argument('--transport', choices=['openrouter', 'openai'], default='openrouter')
    parser.add_argument('--max-output-tokens', type=int, required=True)
    parser.add_argument('--reasoning', choices=['minimal', 'low', 'medium', 'high'], default='low')
    parser.add_argument('--temperature', type=float)
    args = parser.parse_args()
    value = configure(args.model_id, args.folder, args.transport, args.max_output_tokens,
                      args.reasoning, args.temperature)
    print(json.dumps({'model': value['model'], 'result_folder': value['result_folder'], 'api_request_performed': False}, ensure_ascii=False))
