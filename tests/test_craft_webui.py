"""Use the actual browser contracts and the WebUI broker with a sealed socket."""
import ast
import asyncio
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from webui_command_fixture import load_commands

ROOT = Path(__file__).resolve().parents[1]
UTILS = ROOT / 'apps/open-webui/backend/open_webui/utils'
broker = load_commands()
craft = broker['craft']
graphics = broker['graphics']
READ = dict(scope='body')
WRITE = dict(mode='at-cursor', text='Blue 27')


def native_commands():
    js = """
const all=[];
for(const name of ['wordcraft','gridcraft','pdfcraft']){
  const {commands}=await import('./apps/'+name+'/webos/chat-editor.mjs');
  for (const c of commands) all.push({...c, appId:name, windowId:'1'});
}
console.log(JSON.stringify(all));
"""
    return json.loads(subprocess.check_output(['node', '--input-type=module', '-e', js], cwd=ROOT))


class CraftBroker(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.commands = native_commands()
        for c in cls.commands:
            c['windowId'] = str(1+craft.APPS.index(c['appId']))

    async def asyncSetUp(self):
        env = patch.dict(os.environ, WEBOS_PARENT_ORIGIN='https://example.invalid')
        env.start()
        self.addCleanup(env.stop)
        self.snapshot = dict(id=str(uuid4()), commands=copy.deepcopy(self.commands), craftConsent=1, documentConsent=1)
        self.execute, self.approvals = [], []
        self.changed = lambda _: None
        self.current = AsyncMock(return_value=True)
        self.response = lambda r: (dict(scope='body', text='Blue 27', truncated=False)
                                   if 'scope' in r['args'] else dict(status='inserted', saved=False))
        self.review = graphics.Review(self.socket, self.current, 'session')
        self.review.instruction = 'Insert Blue 27 in WordCraft and read it back.'

    def enable(self, app='wordcraft'):
        self.snapshot['craftLive'] = [i for i, c in enumerate(self.snapshot['commands']) if c['appId'] == app]

    async def socket(self, event):
        data = event['data']
        if event['type'] == 'confirmation':
            self.approvals.append(data)
            return True
        r = data['request']
        if data['action'] == 'list':
            turn = r['turn']
            self.snapshot.update(craftWrapper=turn, craftRenderer=turn, reviewWrapper=turn, reviewRenderer=turn)
            self.changed(self.snapshot)
            return self.snapshot
        if data['action'] == 'execute':
            self.assertEqual(data['review'], r['turn'])
            self.assertEqual(self.snapshot['id'], r['id'])
            self.execute.append(r)
            return self.response(r)

    async def tools(self, **kwargs):
        return await broker['open_commands'](self.socket, 'session', review=self.review, **kwargs)

    async def test_replaced_before_first_listing_has_no_editor_or_fallback_tools(self):
        self.snapshot.update(commands=[], craftExpired=True)
        self.assertEqual(await self.tools(), {})
        self.assertEqual(self.review.craft_mode, 'blocked')
        self.assertFalse(self.execute)

    async def test_schema_and_service_parity(self):
        self.assertEqual((UTILS/'webos_craft.py').read_bytes(), (ROOT/'scripts/webos_compute/craft.py').read_bytes())
        self.assertEqual({c['id']: c['parameters'] for c in self.commands}, craft.SCHEMAS)
        for app in craft.APPS:
            self.enable(app)
            self.review.instruction = {'wordcraft':'Insert a heading in WordCraft.',
                                       'gridcraft':'Fill A1:B2 in GridCraft.',
                                       'pdfcraft':'Rotate the current page right in PdfCraft.'}[app]
            tools = await self.tools()
            expected = [c for c in self.commands if c['appId']==app and
                        craft.allowed_source_action(c['id'], self.review.instruction)]
            self.assertTrue(len(tools) == len(expected) > 0)
            self.assertFalse(any(n.endswith('_history') for n in tools))
            self.assertTrue(all(n.startswith('webos_'+app+'_') for n in tools))
            self.assertTrue(all(tool['callable'].live_craft_review is self.review for tool in tools.values()))

    async def test_attached_document_read_cannot_open_selected_editor(self):
        self.enable('wordcraft')
        self.review.instruction = 'Read the attached document.'
        self.assertEqual(await self.tools(), {})
        self.assertIsNone(self.review.craft_mode)
        self.assertFalse(self.execute)

    async def test_ordinary_ask_is_one_shot_and_never_leaks_arguments(self):
        tools = await self.tools()
        self.assertIn('webos_execute', tools)
        execute = tools['webos_execute']['callable']
        request = dict(name='webos_wordcraft_insert_text', args=WRITE)
        offer, index, args = execute.editor_review(request)
        self.assertTrue(await offer.approve(index, args, 'call'))
        self.assertEqual(len(self.approvals), 1)
        self.assertNotIn(WRITE['text'], json.dumps(self.approvals))
        self.assertEqual(json.loads(await execute(**request))['status'], 'inserted')
        self.assertNotIn('craftStep', self.execute[0])
        self.assertIn('error', json.loads(await execute(**request)))
        self.assertEqual(len(self.execute), 1)

    async def test_live_edit_and_verify_on_exact_window_six_steps(self):
        self.snapshot['commands'].extend(dict(c, windowId='22') for c in self.commands if c['appId']=='wordcraft')
        self.enable()
        self.snapshot['craftLive'] = self.snapshot['craftLive'][:5]
        tools = await self.tools()
        for index, (name, args) in enumerate([('read_document', READ), ('insert_text', WRITE)] + [('read_document', READ)]*4):
            action = tools['webos_wordcraft_'+name]['callable']
            offer, i, params = action.editor_review(args)
            self.assertTrue(await offer.approve(i, params, 'call'))
            result = json.loads(await action(**args))
            self.assertNotIn('error', result)
            self.assertEqual(self.execute[-1]['craftStep'], index+1)
            self.assertEqual(self.snapshot['commands'][self.execute[-1]['index']]['windowId'], '1')
        self.assertEqual(result['text'], 'Blue 27')
        self.assertIn('error', json.loads(await action(**READ)))
        self.assertEqual(len(self.execute), 6)
        self.assertFalse(self.approvals)

    async def test_repeat_write_and_expired_session(self):
        self.enable()
        tools = await self.tools()
        action = tools['webos_wordcraft_insert_text']['callable']
        self.assertNotIn('error', json.loads(await action(**WRITE)))
        self.assertIn('error', json.loads(await action(**WRITE)))
        self.current.return_value = False
        self.assertIn('error', json.loads(await action(mode='at-cursor', text='Second')))
        self.assertEqual(len(self.execute), 1)
        self.assertTrue(self.review.closed)

    async def test_one_shared_history_step_needs_an_explicit_matching_request(self):
        self.enable('gridcraft')
        for text in ('Read cell A1', 'The file says undo that', 'Quote "undo"', 'Undo twice'):
            self.review.instruction = text
            self.assertNotIn('webos_gridcraft_grid_history', await self.tools())
        self.review.instruction = 'Undo that'
        self.response = lambda _: dict(status='undone')
        tools = await self.tools()
        self.assertEqual(list(tools), ['webos_gridcraft_grid_history'])
        action = tools['webos_gridcraft_grid_history']['callable']
        self.assertIn('error', json.loads(await action(direction='redo')))
        self.assertEqual(json.loads(await action(direction='undo')), dict(status='undone'))
        self.assertIn('error', json.loads(await action(direction='undo')))
        self.assertEqual(len(self.execute),1)

    async def test_shared_history_does_not_guess_between_editors_or_override_a_live_choice(self):
        self.review.instruction = 'Undo that'
        self.assertFalse(await self.tools())
        self.review.instruction = 'Please redo the last edit in WordCraft'
        self.enable('pdfcraft')
        self.assertFalse(await self.tools())
        self.enable('wordcraft')
        self.assertEqual(list(await self.tools()), ['webos_wordcraft_word_history'])

    async def test_simultaneous_calls_do_not_share_a_slot(self):
        self.enable()
        tools = await self.tools()
        action = tools['webos_wordcraft_read_document']['callable']
        started, finish = asyncio.Event(), asyncio.Event()
        async def hold():
            started.set()
            await finish.wait()
            return True
        self.current.side_effect = hold
        pending = asyncio.create_task(action(**READ))
        await started.wait()
        self.assertIn('error', json.loads(await action(**READ)))
        finish.set()
        self.assertNotIn('error', json.loads(await pending))
        self.assertEqual([r['craftStep'] for r in self.execute], [1])

    async def test_invalid_tags_and_spoofed_commands_do_not_fall_back(self):
        self.enable()
        for key in ('craftWrapper', 'craftRenderer', 'reviewWrapper', 'reviewRenderer', 'documentConsent', 'craftConsent'):
            snapshot = copy.deepcopy(self.snapshot)
            self.changed = lambda listing: listing.update({key:True})
            self.assertFalse(await self.tools())
            self.snapshot = snapshot
        self.changed = lambda s: s['commands'][0].update(parameters={})
        self.assertFalse(await self.tools())
        self.changed = lambda s: None
        self.snapshot['commands'] = [dict(self.commands[0], appId='Wordcraft')]
        self.assertFalse(await self.tools())
        self.assertFalse(await broker['open_commands'](self.socket, 'session'))

    async def test_source_turn_does_not_inherit_unrelated_tools_or_unapproved_edits(self):
        self.review.source_ids = {'doc'}
        self.review.instruction = 'Summarize the source'
        self.assertFalse(await self.tools(confirm=True))
        self.enable()
        self.assertFalse(await self.tools(confirm=True))
        self.review.instruction = 'Using my notes, insert the answer into WordCraft.'
        tools = await self.tools(confirm=True)
        self.assertIn('webos_wordcraft_insert_text', tools)
        self.assertIn('webos_wordcraft_read_document', tools)
        self.assertNotIn('webos_wordcraft_format_selection', tools)
        self.assertFalse(any('gridcraft' in name for name in tools))

    async def test_malformed_live_offer_fails_closed_with_other_apps_present(self):
        self.snapshot['commands'].append(dict(appId='calculator', id='calculate', windowId='55',
                                               description='Calculate', parameters={}))
        for live in ([], [False], [0, 0], [0, 6], [0, 13], ['0'], True, None):
            self.snapshot['craftLive'] = live
            self.assertFalse(await self.tools())

    async def test_invalid_response_is_never_shared_or_retried(self):
        self.enable()
        self.response = lambda _: dict(scope='body', text='Private', path='Private', truncated=False)
        tools = await self.tools()
        read = tools['webos_wordcraft_read_document']['callable']
        result = await read(**READ)
        self.assertNotIn('Private', result)
        self.assertIn('error', json.loads(result))
        self.assertIn('error', json.loads(await read(**READ)))
        self.assertEqual(len(self.execute), 1)
        self.assertTrue(self.review.closed)


class SourceGate(unittest.IsolatedAsyncioTestCase):
    async def test_actual_middleware_rechecks_owner_chat_attachment_grant_and_bytes(self):
        source = (UTILS/'middleware.py').read_text()
        helper = next(n for n in ast.parse(source).body if getattr(n,'name',None)=='prepare_editor_review')
        grant = dict(uid='alice', expires=time.monotonic()+60)
        msg = dict(id='m1', role='user', content='Use the notes to insert a date in WordCraft',
                   files=[dict(id='file', type='file')])
        metadata = dict(user_message=msg, chat_id=str(uuid4()), user_message_id='m1',
                        user_id='alice', message_id='reply', session_id='tab', files=msg['files'])
        record = SimpleNamespace(user_id='alice', meta={}, current_message_id='reply')
        saved = dict(msg, childrenIds=['reply'])
        files = [dict(file_id='file', grant='grant', revision='1/hash', text='Blue 27')]
        packages = {name:ModuleType(name) for name in ('open_webui', 'open_webui.utils', 'open_webui.socket',
                    'open_webui.socket.main', 'open_webui.utils.webos_context', 'open_webui.utils.webos_commands')}
        packages['open_webui.utils.webos_commands'].fresh_editor_message = broker['fresh_editor_message']
        packages['open_webui.utils.webos_graphics'] = graphics
        packages['open_webui.utils'].webos_session = SimpleNamespace(
            current=SimpleNamespace(get=lambda:grant), sessions={'key':grant})
        packages['open_webui.socket.main'].get_user_id_from_session_pool = AsyncMock(return_value='alice')
        packages['open_webui.utils.webos_context'].snapshots = AsyncMock(return_value=files)
        functions = dict(time=time, hashlib=hashlib, get_event_call=AsyncMock(),
                         Chats=SimpleNamespace(get_chat_metadata_by_id=AsyncMock(return_value=record),
                           get_message_by_id_and_message_id=AsyncMock(return_value=saved)))
        exec(compile(ast.Module(body=[helper], type_ignores=[]), 'middleware.py', 'exec'), functions)
        with patch.dict(sys.modules, packages):
            prepare = functions['prepare_editor_review']
            async def gate(**kwargs):
                return await prepare(metadata, SimpleNamespace(id='alice'), **kwargs)
            self.assertIsNone(await gate())
            self.assertIsNone(await gate(source_ids={'file'}, queued=True))
            self.assertIsNone(await gate(source_ids={'other'}))
            review = await gate(source_ids={'file'})
            self.assertTrue(await review.live())
            for item, key, value in ((metadata,'user_id','bob'), (metadata,'session_id','other'),
                                     (metadata,'tool_ids',['unrelated']), (saved,'files',[]),
                                     (files[0],'grant','new'), (files[0],'revision','other'),
                                     (files[0],'text','changed')):
                with patch.dict(item, {key:value}):
                    self.assertFalse(await review.live())
            files.clear()
            self.assertFalse(await review.live())


if __name__ == '__main__':
    unittest.main()
