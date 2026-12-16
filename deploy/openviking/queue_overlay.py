"""Add Assistant to a queue-based AI Chat gateway without replacing its accounting or transport."""
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parents[2] / 'scripts'


def section(text, start, end):
    offset = text.index(start)
    return text[offset:text.index(end, offset)]


def overlay(original, name):
    source = (ROOT / name).read_text()
    if name == 'ai_chat_sso.py':
        start, end = '        self.wordcraft = None', '    async def launch('
        result = original[:original.index(start)] + section(source, '        self.assistant = None', end) + original[original.index(end):]
        marker = '        app.cleanup_ctx.append(transport)\n'
        assert result.count(marker) == 1
        result = result.replace(marker, marker + section(source, '        if self.retrieval:\n            app.cleanup_ctx.append', "        app.router.add_post(PREFIX + '/webos-session'"))
        assert section(original, '    async def complete(', '    async def document_ticket(') in result
    elif name == 'webos_compute/ai_chat.py':
        start, end = '    documents = {}', '    headers = {'
        result = original[:original.index(start)] + section(source, start, end) + original[original.index(end):]
        marker = '    req = Request(INFERENCE,'
        assert result.count(marker) == 1
        result = result.replace(marker, """    if retrieval and actor:
        if refresh() != sources or wordcraft.access.assistant.options(subject, 'ai-chat', thread) != options:
            raise ValueError('Document access or chat settings changed. Ask again.')
""" + marker)
        start, end = '    result = json.loads(raw)', "    return {'text': text, 'finish':"
        result = result[:result.index(start)] + section(source, start, "    return {'text': text, '_worker':") + result[result.index(end):]
        assert section(original, marker, start) in result
    else:
        raise ValueError('Unsupported gateway module')
    compile(result, name, 'exec')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    for name in ['ai_chat_sso.py', 'webos_compute/ai_chat.py']:
        path = args.output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x') as file:
            file.write(overlay((args.baseline / name).read_text(), name))
