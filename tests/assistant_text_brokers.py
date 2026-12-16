"""Check how both real chat brokers map a mounted Text listing. Transport stays offline."""
import asyncio
import json
import os
import runpy
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def check_text_listing(listing, client):
    expected = {c['id']: (i, c['parameters']) for i, c in enumerate(listing['commands'])
                if c['appId'] == 'text'}
    assert set(expected) == {'inspect-document', 'review-save-copy'}
    inspect = expected['inspect-document'][1]
    copy = expected['review-save-copy'][1]
    for schema in (inspect, copy):
        assert schema['type'] == 'object' and schema['additionalProperties'] is False
    assert inspect['properties'] == {}
    assert copy['required'] == ['editToken'] and set(copy['properties']) == {'editToken'}
    assert copy['properties']['editToken']['type'] == 'string'

    def arguments(command):
        return {} if command == 'inspect-document' else {'editToken': 'placeholder'}

    def request_matches(sent, index, args):
        assert sent['index'] == index and sent['id'] == listing['id'] and sent['args'] == args

    def check_ai(draft):
        broker_type = runpy.run_path(str(ROOT/'scripts/webos_compute/browser_tools.py'))['BrowserTools']
        actor = dict(subject='member', sid='session', scope='chat/saved')
        if draft:
            actor['tool_draft'] = '2bffe037-3773-42b2-a1df-58f60752f349'
        broker = broker_type(None, None)
        sent = []

        def rpc(identity, action, request, ticket, saved):
            assert identity[2] == ('draft/' + actor['tool_draft'] if draft else 'saved')
            if action == 'list':
                return 't', dict(calculator=True, applications=True), listing
            sent.append(request)
            return 't', {}, dict(committed=True)

        broker.rpc = rpc
        tools = broker.discover(actor)
        for command, (index, schema) in expected.items():
            spec, invoke = tools[f'browser_text_{command}_{index}']
            assert spec['function']['parameters'] == schema
            invoke(arguments(command))
            request_matches(sent[-1], index, arguments(command))
        assert len(sent) == 2

    async def check_webui(paged):
        helper = ROOT/'apps/open-webui/backend/open_webui/utils/webos_commands.py'
        open_commands = runpy.run_path(str(helper))['open_commands']
        sent = []

        async def call(event):
            data = event['data']
            if data['action'] == 'list':
                extra = [dict(appId='drawing', windowId='3', id='test'+str(i), description='test',
                              parameters=dict(type='object', properties={})) for i in range(8)] if paged else []
                return dict(listing, commands=listing['commands'] + extra)
            sent.append(data['request'])
            return dict(committed=True)

        tools = await open_commands(call, 'session')
        if paged:
            page = json.loads(await tools['webos_commands']['callable'](query='text_'))
            schemas = {entry['name']: entry['parameters'] for entry in page['commands']}
        for command, (index, schema) in expected.items():
            name = 'webos_text_' + command.replace('-', '_')
            args = arguments(command)
            if paged:
                assert schemas[name] == schema
                await tools['webos_execute']['callable'](name, args)
            else:
                assert tools[name]['spec']['parameters'] == schema
                await tools[name]['callable'](**args)
            request_matches(sent[-1], index, args)
        assert len(sent) == 2

    if client == 'ai-chat':
        check_ai(True)
        check_ai(False)
    else:
        assert client == 'open-webui'
        # Playwright's synchronous API already owns the caller thread's event loop.
        with patch.dict(os.environ, WEBOS_PARENT_ORIGIN='https://desktop.invalid'), ThreadPoolExecutor(1) as pool:
            for paged in (False, True):
                pool.submit(asyncio.run, check_webui(paged)).result()
