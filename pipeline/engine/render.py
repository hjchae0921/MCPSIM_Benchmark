"""Fill the existing prompt slots without changing their scientific content."""
import json
import re


def render(source, card, graph, previous):
    if source.count('{{CARD_JSON}}') != 1 or source.count('{{API_KNOWLEDGE_GRAPH}}') != 1:
        raise ValueError('Prompt input slots are missing or ambiguous.')
    replacements = {
        'CARD_JSON': json.dumps(card, ensure_ascii=False, indent=2),
        'API_KNOWLEDGE_GRAPH': graph,
        'PREVIOUS_STAGE_CODE': '```python\n' + previous + '\n```',
        'FORMULATION': '',
    }
    text = re.sub(r'\{\{([A-Z_]+)\}\}', lambda match: replacements[match[1]], source)
    header, separator, user = text.partition('=== USER MESSAGE ===\n')
    if not separator:
        raise ValueError('The prompt has no user message delimiter.')
    return header.removeprefix('=== SYSTEM MESSAGE ===\n').strip(), user.strip(), text


def code_text(response):
    message = ((response.get('choices') or [{}])[0].get('message') or {})
    content = message.get('content') or ''
    if not isinstance(content, str):
        raise ValueError('The model returned no text code content.')
    blocks = re.findall(r'```(?:python|py)?\s*\n(.*?)```', content, re.S)
    return ('\n\n'.join(blocks) if blocks else content).strip() + '\n'


def repair_prompt(original, code, diagnostic):
    return (original + '\n\n## Last attempt\n```python\n' + code
            + '\n```\n\n## Execution or card-contract error\n```json\n'
            + json.dumps(diagnostic, ensure_ascii=False, separators=(',', ':'))
            + '\n```\nReturn complete corrected Python source for this stage only. '
            + 'Preserve the supplied card and earlier-stage objects.')
