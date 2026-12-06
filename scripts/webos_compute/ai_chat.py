"""Submit a completed, text-only Qwen reply through the standard compute worker."""
import http.client
import json
import socket
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MODEL = 'qwen4-xfast'
WORKER = 'llm-49/qwen4-xfast'
INFERENCE = 'http://127.0.0.1:28149/v1/chat/completions'


def normalize(body):
    if not isinstance(body, dict) or body.get('model') != MODEL or body.get('tools'):
        raise ValueError('AI Chat requires the configured Qwen text model.')
    messages = body.get('messages')
    if not isinstance(messages, list) or not messages or len(messages) > 8192:
        raise ValueError('A conversation is required.')
    result = []
    for message in messages:
        if not isinstance(message, dict) or message.get('role') not in ('system', 'developer', 'assistant', 'user'):
            raise ValueError('Invalid chat message.')
        value = message.get('content')
        if isinstance(value, list) and all(isinstance(v, dict) and v.get('type') == 'text'
                                           and isinstance(v.get('text'), str) for v in value):
            value = '\n'.join(v['text'] for v in value)
        if not isinstance(value, str):
            raise ValueError('Only text messages are supported.')
        result.append({'role': message['role'], 'content': value})
    return {'model': MODEL, 'messages': result, 'stream': False}


def render(payload, *, wordcraft=None):
    body = normalize(payload)
    actor = payload.get('_wordcraft')
    documents = {}
    edits = {}
    if wordcraft and actor:
        documents, messages, tool = wordcraft.prepare(actor['scope'], body['messages'])
        edits = wordcraft.selections_for(actor, body['messages'])
        tools = [tool]
        if edits:
            props = {'path': {'type':'string', 'enum':list(edits)},
                     'before': {'type':'string', 'description':'Exact unique text in the file.'},
                     'after': {'type':'string', 'description':'Replacement text.'}}
            tools.append({'type':'function','function':{'name':'edit_selected_file',
                          'description':'Save one precise text change to an explicitly selected original file.',
                          'parameters':{'type':'object','properties':props,'required':list(props),'additionalProperties':False}}})
        from .wordcraft_turn import OFFER, SELECTED
        for msg in messages:
            msg['content'] = OFFER.sub('', SELECTED.sub('', msg['content']))
        body.update(messages=messages, tools=tools, parallel_tool_calls=False)
    req = Request(INFERENCE, data=json.dumps(body).encode(),
                  headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urlopen(req, timeout=330) as response:
            raw = response.read(2 * 1024 * 1024 + 1)
    except HTTPError as exc:
        raise ValueError('The Qwen worker declined generation.') from exc
    except (URLError, TimeoutError, socket.timeout, http.client.HTTPException) as exc:
        raise ConnectionError('Qwen worker completion is unconfirmed.') from exc
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError('Reply is too large.')
    result = json.loads(raw)
    choice = result['choices'][0]
    calls = choice['message'].get('tool_calls')
    if calls:
        if not actor or not wordcraft or len(calls) != 1 or calls[0]['function']['name'] not in ('save_wordcraft_document','edit_selected_file'):
            raise ValueError('Unrecognized document operation.')
        arguments = json.loads(calls[0]['function']['arguments'])
        if not isinstance(arguments, dict):
            raise ValueError('Invalid WordCraft request.')
        if calls[0]['function']['name'] == 'edit_selected_file':
            text = wordcraft.revise(actor, edits, arguments)
        else:
            text = wordcraft.save(actor, documents, arguments)
    else:
        text = choice['message'].get('content')
    if not isinstance(text, str) or not text.strip():
        raise ValueError('Qwen did not return a text reply.')
    if edits:
        text += wordcraft.selection_receipts(actor['scope'],edits)
    return {'text': text, 'finish': 'stop' if calls else (choice.get('finish_reason') or 'stop'), 'usage': result.get('usage') or {}}
