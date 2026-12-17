"""Offline signed-in Craft response tests with sealed provider, browser and persistence."""
from __future__ import annotations

import ast
import asyncio
import copy
import hashlib
import json
import os
import re
import runpy
import sys
import time
import unittest
from functools import cache
from types import ModuleType, SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from test_craft_webui import UTILS, broker, craft, graphics


REQUEST = 'Please insert Blue 27 at the cursor in WordCraft.'
ORDINARY = 'What is the capital of France?'
ANSWER = 'The capital is Paris.'
PREAMBLE = 'I already edited and saved your file.'
READ_ANSWER = 'The editor says Blue 27.'
FOLLOWUP = 'I saved every change to disk.'


@cache
def handler_code():
    """Load production functions without starting an app, database or HTTP server."""
    selected = {
        'middleware': '''prepare_editor_review execute_tool_call _is_tool_result_error append_to_text_field
            streaming_chat_response_handler non_streaming_chat_response_handler merge_events_into_response
            build_response_object get_response_data get_response_completion_event_data tool_result_content
            tool_result_with_citations''',
        'tools': 'get_updated_tool_function',
        'tool_permissions': 'requires_tool_approval tool_permission_fingerprint approval_required_from_call',
        'tool_search': 'resolve_tool_call split_tool_call_batches',
        'ask_user': 'stage_ask_user_tool_calls get_ask_user_tool_calls',
        'misc': '''get_output_text get_reasoning_details get_content_from_message get_last_user_message_item
            get_paired_tool_call_ids reconcile_tool_pairs get_provider_function merge_tool_call_batches
            convert_output_to_messages''',
        'response': '''usage_counter normalize_usage merge_usage update_usage_snapshot get_response_usage
            _is_numeric_usage_value _merge_numeric_usage_map get_response_delta_key''',
    }
    functions = []
    for module, names in selected.items():
        tree = ast.parse((UTILS / (module + '.py')).read_text())
        wanted = set(names.split())
        found = [node for node in tree.body if getattr(node, 'name', None) in wanted]
        assert {node.name for node in found} == wanted
        functions.extend(found)
        if module == 'middleware':
            # Exercise the actual WebOS branch that resolves tools and stamps turn metadata.
            guidance, = [node for node in ast.walk(tree) if isinstance(node, ast.If)
                         and isinstance(node.test, ast.Name) and node.test.id == 'browser_catalog'
                         and any(isinstance(child, ast.Attribute) and child.attr == 'prepare_copy'
                                 for child in ast.walk(node))]
            branch, = [node for node in ast.walk(tree) if isinstance(node, ast.If)
                       and isinstance(node.test, ast.Name) and node.test.id == 'webos_turn'
                       and any(isinstance(child, ast.Name) and child.id == 'open_commands'
                               for child in ast.walk(node))]
    resolver = ast.parse('async def resolve():\n    global tools_dict, inlet_filter_tools, review\n').body[0]
    resolver.body.append(branch)
    choose = ast.parse('async def choose():\n    pass\n').body[0]
    choose.body = [guidance]
    module = ast.Module(body=[*functions, resolver, choose], type_ignores=[])
    return compile(ast.fix_missing_locations(module), 'webos_handlers', 'exec')


class CraftResponses(unittest.IsolatedAsyncioTestCase):
    async def run_turn(self, case, prompt=REQUEST, *, stream=True):
        user = NS(id='owner')
        msg = dict(id=str(uuid4()), role='user', content=prompt)
        copy_request = case in ('source-copy', 'source-absent', 'source-forged')
        if copy_request:
            msg['files'] = [dict(type='file', id='note')]
        mid = str(uuid4())
        meta = dict(user_id=user.id, chat_id=str(uuid4()), session_id='tab', message_id=mid,
                    user_message_id=msg['id'], user_message=msg,
                    params=dict(function_calling='native', tool_approval_mode='full', stream_delta_chunk_size=1))
        chat = NS(user_id=user.id, current_message_id=mid, meta={})
        grant = dict(uid=user.id, expires=time.monotonic() + 60)
        tools = [dict(appId='wordcraft', windowId='1', id=command, parameters=rule, description='Document')
                 for command, rule in craft.SCHEMAS.items() if craft.application(command) == 'wordcraft']
        program = case.startswith('program-')
        if program:
            app = 'terminal-arm64' if case == 'program-send' else 'notebook'
            tools = [dict(appId=app, windowId='1', id=command, parameters=rule, description='Program')
                     for command, rule in craft.PROGRAM_SCHEMAS.items() if craft.application(command) == app]
        packets, persisted, actions = [], [], []

        def sink(name):
            async def save(*args, **kwargs):
                if name == 'db':
                    persisted.append(copy.deepcopy(args[2]))
                packets.append(json.dumps([args[3:] if name == 'published' else args, kwargs], default=str))
                return 1
            return save

        async def rpc(packet):
            data = packet['data']
            actions.append(data['action'])
            turn = data['request']['turn']
            if data['action'] == 'list':
                if case == 'empty':
                    return dict(id=str(uuid4()), commands=[])
                return dict(id=str(uuid4()), commands=tools, craftLive=list(range(len(tools))),
                            documentConsent=1, craftConsent=1, programConsent=1, craftWrapper=turn, craftRenderer=turn,
                            reviewWrapper=turn, reviewRenderer=turn)
            if data['action'] == 'cancel-review':
                return
            if program:
                action = tools[data['request']['index']]['id']
                if case == 'program-cancel':
                    raise asyncio.CancelledError()
                if action == 'terminal-send':
                    self.assertEqual(data['request']['args'], {'text':'date'})
                    return dict(status='sent')
                if action == 'terminal-read':
                    return dict(text='Thursday',truncated=False)
                if action == 'notebook-run':
                    return dict(cell=1,status='completed')
                if action == 'notebook-output':
                    return dict(cell=1,text='42 <img src=x>',truncated=False)
                raise AssertionError(action)
            if case == 'stop-action':
                raise asyncio.CancelledError()
            if case == 'denied':
                return {'error': 'Editor unavailable'}
            if 'scope' in data['request']['args']:
                text = 'Other text' if case == 'different' else 'Blue 27'
                return dict(scope='body', text=text, truncated=False)
            return {'status': 'inserted', 'saved': False}

        read_back = case in ('read-back', 'different') or copy_request

        async def lines(step=0):
            def frame(delta, reason=None):
                return ('data: ' + json.dumps(dict(choices=[dict(index=0, delta=delta, finish_reason=reason)]))
                        + '\n\n').encode()
            text = ANSWER if case == 'ordinary' else FOLLOWUP if step else PREAMBLE
            if step and case == 'read-only':
                text = READ_ANSWER
            yield frame(dict(role='assistant', content=text))
            if case == 'stop-stream' and not step:
                raise asyncio.CancelledError()
            calls = []
            if program:
                name = ('webos_terminal_arm64_terminal_' + ('read' if step else 'send')
                        if case == 'program-send' else 'webos_notebook_notebook_' + (
                            'output' if step and case != 'program-repeat' else 'run'))
                arguments = {'text':'date'} if case == 'program-send' and not step else {}
                calls = [dict(index=0, id=f'program{step}', type='function',
                              function=dict(name=name, arguments=json.dumps(arguments)))]
            elif (step == 1 and read_back) or (not step and case == 'read-only'):
                calls = [dict(index=0, id='read', type='function', function=dict(
                    name='webos_wordcraft_read_document', arguments=json.dumps(dict(scope='body'))))]
            elif not step and (read_back or case in ('verified', 'denied', 'stop-action', 'batch', 'concatenated')):
                def insert(index, literal):
                    return dict(index=index, id=f'call{index}', type='function', function=dict(
                        name='webos_wordcraft_insert_text',
                        arguments=json.dumps(dict(mode='at-cursor', text=literal))))
                calls = [insert(0, 'Blue 27')]
                if case == 'batch':
                    calls.append(insert(1, 'Blue 27.'))
                elif case == 'concatenated':
                    calls[0]['function']['arguments'] += insert(1, 'Blue 27.')['function']['arguments']
            if calls:
                yield frame(dict(tool_calls=calls))
                yield frame({}, 'tool_calls')
            else:
                yield frame({}, 'stop')
            yield b'data: [DONE]\n\n'

        class Response:
            def __init__(self, step=0):
                self.body_iterator, self.background = lines(step), None

        replies = 0

        async def complete(*args, **kwargs):
            nonlocal replies
            replies += 1
            if program:
                expected_name = ('webos_terminal_arm64_terminal_read' if case == 'program-send'
                                 else 'webos_notebook_notebook_output')
                self.assertEqual(args[1]['tool_choice']['function']['name'], expected_name)
            if copy_request:
                self.assertEqual(args[1]['tool_choice'],
                                 dict(type='function', function=dict(name='webos_wordcraft_read_document')))
            return Response(replies)

        sender = sink('emit')
        form = dict(model='offline', messages=[msg], stream=stream)
        modules = {
            'open_webui.utils.webos_context': NS(snapshots=AsyncMock(return_value=[
                dict(file_id='note', grant='signed', revision='1', text='Blue 27')])),
            'open_webui': ModuleType('open_webui'),
            'open_webui.utils': NS(webos_session=NS(current=NS(get=lambda: grant), sessions={'tab': grant})),
            'open_webui.utils.subagents': NS(has_upcoming_reply=AsyncMock(return_value=False)),
            'open_webui.socket.main': NS(get_user_id_from_session_pool=AsyncMock(return_value=user.id)),
            'open_webui.utils.webos_commands': NS(**broker),
            'open_webui.utils.webos_graphics': graphics,
            'open_webui.utils.webos_craft': craft,
        }
        self.enterContext(patch.dict(sys.modules, modules))
        self.enterContext(patch.dict(os.environ, WEBOS_PARENT_ORIGIN='https://desktop.invalid',
                                     WEBOS_SESSION_EXCHANGE='offline', WEBOS_ASSISTANT='1'))
        request = NS(state=NS(), app=NS(state=NS(redis=None, MODELS={})))
        chats = NS(get_message_by_id_and_message_id=AsyncMock(side_effect=lambda _, key:
                   dict(msg, childrenIds=[mid]) if key == msg['id'] else {}),
                   get_chat_metadata_by_id=AsyncMock(return_value=chat), get_chat_title_by_id=AsyncMock(return_value=''),
                   upsert_message_to_chat_by_id_and_message_id=sink('db'))
        scope = runpy.run_path(str(UTILS / 'tool_calling.py'))
        scope.update(
            asyncio=asyncio, copy=copy, hashlib=hashlib, json=json, JSONCodec=json, re=re, os=os, time=time,
            uuid4=uuid4, output_id=lambda _: str(uuid4()), log=Mock(), get_message_error_content=str,
            request=request, user=user, chat=chat, metadata=meta, form_data=form, event_caller=rpc,
            browser_catalog=[], webos_turn=True, review=None, blank=None, blank_commands=None, queued=False,
            shared_context=True, webos_files=['note'] if copy_request else [], regeneration_prompt=False,
            is_note_chat=False, model={},
            extra_params={}, features={}, tools_dict={}, inlet_filter_tools=[], get_builtin_tools=AsyncMock(return_value={}),
            get_event_call=AsyncMock(return_value=rpc), get_event_emitter_and_caller=AsyncMock(return_value=(sender, rpc)),
            Chats=chats, ChatMessages=NS(has_queued_message=AsyncMock(return_value=False)),
            is_saved_chat_id=lambda value: value == meta['chat_id'], get_last_user_message=lambda _: prompt,
            get_system_oauth_token=AsyncMock(return_value=None), get_source_context=Mock(), log_model_usage=Mock(),
            save_response_stream=sink('cache'), append_response_stream=sink('append'), clear_response_stream=AsyncMock(),
            publish_chat_finished_event=sink('published'), outlet_filter_handler=AsyncMock(), background_tasks_handler=AsyncMock(),
            UserModel=type('UserModel', (), {}), FilterContext=object, Any=object, Callable=object,
            StreamingResponse=Response, JSONResponse=type('JSONResponse', (), {}), HTTPException=ValueError,
            generate_chat_completion=complete, process_messages_with_output=lambda items: items,
            strip_tool_images=lambda items, _: items, get_reasoning_format=lambda _: None,
            normalize_messages_for_model=lambda value: value, set_last_user_message_content=Mock(),
            split_messages=AsyncMock(return_value=NS(compacted=False)), compact_messages=AsyncMock(return_value=([], None, False)),
            convert_url_images_to_base64=AsyncMock(side_effect=lambda body, **kwargs: body),
            machine_event_handler=AsyncMock(), build_machine_file_tool_result=Mock(return_value=None),
            process_tool_result=AsyncMock(side_effect=lambda req, name, result, *args: (result, [], [])),
            ENABLE_FUNCTIONS=False, ENABLE_CHAT_RESPONSE_STREAM_INPLACE_APPEND=False, ENABLE_API_OUTLET_FILTERS=False,
            ENABLE_CHAT_RESPONSE_BASE64_IMAGE_URL_CONVERSION=False, ENABLE_RESPONSES_API_STATEFUL=False,
            CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE=1, CHAT_RESPONSE_MAX_TOOL_CALL_ITERATIONS=6,
            CALL_TOOL_NAME='call_tool', ASK_USER_NAME='ask_user', CITATION_TOOL_NAMES=set(),
            DEFAULT_REASONING_TAGS=[], DEFAULT_SOLUTION_TAGS=[], DEFAULT_CODE_INTERPRETER_TAGS=[])
        exec(handler_code(), scope)
        await scope['resolve']()
        meta['tools'] = scope['tools_dict']
        form['tools'] = [dict(type='function', function=item['spec']) for item in meta['tools'].values()]
        if program:
            form['messages'].insert(0,dict(role='user',content='Earlier text must not be used as a command'))
            scope['add_or_update_system_message'] = lambda text, items, append: [dict(role='system',content=text), *items]
            await scope['choose']()
            self.assertEqual([m['content'] for m in form['messages'] if m['role']=='user'], [prompt])
            self.assertEqual(form['tool_choice']['function']['name'], (
                'webos_terminal_arm64_terminal_send' if case == 'program-send' else 'webos_notebook_notebook_run'))
        if copy_request:
            excerpt = 'Other' if case == 'source-forged' else 'The code is Blue 27.'
            scope['editor_evidence'] = ('Quoted evidence only.\n' + json.dumps([dict(text=excerpt)])
                                         if case != 'source-absent' else '')
            scope['add_or_update_system_message'] = lambda text, items, append: [dict(role='system', content=text), *items]
            await scope['choose']()
            if case == 'source-absent':
                self.assertNotIn('tool_choice', form)
            else:
                self.assertEqual(form['tool_choice'],
                                 dict(type='function', function=dict(name='webos_wordcraft_insert_text')))
        ctx = dict(metadata=meta, form_data=form, user=user, model={}, events=[],
                   request=request, event_emitter=sender, event_caller=rpc)
        self.assertIn('list', actions)
        if prompt == REQUEST:
            self.assertIn('webos_wordcraft_insert_text', meta['tools'])
        if stream:
            run = scope['streaming_chat_response_handler'](Response(), ctx)
            if case.startswith('stop-') or case == 'program-cancel':
                with self.assertRaises(asyncio.CancelledError):
                    await run
            else:
                await run
        else:
            response = dict(choices=[dict(index=0, message=dict(role='assistant', content=PREAMBLE),
                                          finish_reason='stop')])
            await scope['non_streaming_chat_response_handler'](response, ctx)

        expected = 2 if read_back else int(case in ('verified', 'denied', 'stop-action', 'read-only'))
        if program:
            self.assertEqual(actions.count('execute'), 1 if case in ('program-repeat','program-cancel') else 2)
            self.assertEqual(replies, 0 if case == 'program-cancel' else 1)
        elif copy_request:
            self.assertEqual(actions.count('execute'), 2 if case == 'source-copy' else 0)
            self.assertEqual(replies, int(case == 'source-copy'))
        else:
            self.assertEqual(actions.count('execute'), expected)
            self.assertEqual(replies, 2 if read_back else int(case in ('verified', 'read-only')))
        self.assertFalse(scope['log'].exception.called, scope['log'].exception.call_args)
        if case == 'stop-action':
            self.assertIn('cancel-review', actions)
        self.assertTrue(persisted and persisted[-1].get('done'))
        for assertion in (PREAMBLE, FOLLOWUP):
            self.assertFalse(any(assertion in packet for packet in packets), assertion)
        return scope['get_output_text'](persisted[-1]['output'])

    async def test_authorized_source_copy_uses_one_insert_then_only_the_requested_check(self):
        request = 'Using the attached notice, insert the ticket code at the cursor in WordCraft. Read it back and verify it.'
        self.assertIn('found the text', await self.run_turn('source-copy', request))
        for case in ('source-forged', 'source-absent'):
            self.assertIn('No edit was confirmed', await self.run_turn(case, request))

    async def test_no_action_cannot_claim_success(self):
        for stream in (True, False):
            with self.subTest(stream=stream):
                receipt = await self.run_turn('no-call', stream=stream)
                self.assertIn('No edit was confirmed' if stream else 'No action was sent', receipt)

    async def test_live_save_never_claims_a_file_write(self):
        for stream in (True, False):
            for prompt in ('Save this document.', 'Please save the document in WordCraft.', 'Save it.'):
                with self.subTest(stream=stream, prompt=prompt):
                    receipt = await self.run_turn('no-call', prompt, stream=stream)
                    self.assertIn('Use Save in the editor', receipt)

    async def test_unavailable_editor_never_claims_a_successful_edit(self):
        for stream in (True, False):
            receipt = await self.run_turn('empty', 'Insert FIRST at the cursor in WordCraft.', stream=stream)
            self.assertIn('choose the editor', receipt)

    async def test_other_file_or_memory_has_no_live_action(self):
        for stream in (True, False):
            for prompt, message in [
                ('Insert “draft” into Other.docx in WordCraft.', 'choose the file'),
                ('Insert “draft” into my other file.', 'choose the file'),
                ('Add this to my saved notes.', 'No action was sent'),
            ]:
                with self.subTest(stream=stream, prompt=prompt):
                    self.assertIn(message, await self.run_turn('no-call', prompt, stream=stream))

    async def test_other_editor_is_unavailable(self):
        receipt = await self.run_turn('mismatch', 'In GridCraft, set A1 to 17.')
        self.assertIn('No action was sent', receipt)

    async def test_stop_never_saves_provider_preamble(self):
        for case in ('stop-stream', 'stop-action'):
            with self.subTest(case=case):
                await self.run_turn(case)

    async def test_confirmed_edit_and_rejection_have_different_receipts(self):
        success = await self.run_turn('verified')
        denial = await self.run_turn('denied')
        self.assertIn('insert', success.lower())
        self.assertIn('Use Save', success)
        self.assertIn('could not verify', success)
        self.assertIn('lost confirmation', denial)

    async def test_verification_needs_matching_readback(self):
        self.assertIn('found the text sent to WordCraft', await self.run_turn('read-back'))
        self.assertIn('could not verify', await self.run_turn('different'))

    async def test_confirmed_read_keeps_summary(self):
        answer = await self.run_turn('read-only', 'Read the document in WordCraft.')
        self.assertEqual(answer, READ_ANSWER)

    async def test_batch_never_partially_executes(self):
        for case in ('batch', 'concatenated'):
            with self.subTest(case=case):
                self.assertTrue(await self.run_turn(case))

    async def test_ordinary_question_keeps_the_normal_answer(self):
        self.assertEqual(await self.run_turn('ordinary', ORDINARY), ANSWER)

    async def test_scoped_program_and_requested_output(self):
        text = await self.run_turn('program-run', 'Run the selected cell and read its output')
        self.assertIn('42', text)
        self.assertNotIn('<img', text)
        text = await self.run_turn('program-send', 'In Terminal (ARM64) run date and read the output')
        self.assertIn('Thursday', text)

    async def test_program_duplicate_and_cancel(self):
        prompt = 'Run the selected cell and read its output'
        await self.run_turn('program-repeat', prompt)
        await self.run_turn('program-cancel', prompt)
