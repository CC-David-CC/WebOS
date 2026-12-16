"""Synthetic authenticated chat, saved socket and provider on local aiohttp test transports."""
import asyncio
import json
import secrets
import threading
import time
import unittest
from contextlib import nullcontext
from unittest.mock import Mock, patch

from aiohttp import ServerDisconnectedError, ClientSession, ClientTimeout, DummyCookieJar, web
from aiohttp.test_utils import TestServer

from webos_compute import ai_chat, browser_tools, chat_router
from test_ai_blank_provider import sso, uid, unavailable
from test_conversion_review import ARGS, NAME, REQUEST, listing


class ConversionProvider(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.thread = uid()
        self.grant = sso.Grant('owner', 'synthetic', uid(), time.monotonic() + 3600)
        gateway = self.gateway = sso.AIChat.__new__(sso.AIChat)
        gateway.lock = threading.Lock()
        gateway.key = secrets.token_bytes(32)
        gateway.origin = 'https://desktop.invalid'
        gateway.sessions = {'synthetic': self.grant}
        gateway.turns = {}
        gateway.active = Mock(return_value=True)
        gateway.assistant = Mock()
        gateway.assistant.tools.return_value = dict(applications=True, calculator=False, revision='7')
        gateway.browser_tools = browser_tools.BrowserTools(gateway, sso.COOKIE)
        gateway.wordcraft = Mock()
        gateway.wordcraft.access.context.return_value = []
        gateway.wordcraft.access.browser_tools = gateway.browser_tools
        self.enterContext(patch.object(chat_router, 'catalog', return_value={'models':[ai_chat.MODEL, 'qwen4-test-gpu']}))
        self.enterContext(patch.object(ai_chat, 'route', return_value=nullcontext(('unused','mock'))))
        self.enterContext(patch.object(ai_chat, 'urlopen', unavailable))
        self.enterContext(patch.object(sso.control, 'call', unavailable))
        self.record = dict(owner=self.grant.subject, id=self.thread, model=ai_chat.MODEL)
        self.enterContext(patch.object(sso.control, 'thread', return_value=self.record))
        self.settle = self.enterContext(patch.object(sso.control, 'settle'))
        call = dict(type='function', id='x', function=dict(name=NAME, arguments=json.dumps(ARGS)))
        choice = dict(finish_reason='tool_calls', message=dict(content='UNTRUSTED saved!', tool_calls=[call]))
        self.generate = self.enterContext(patch.object(sso.control, 'generate', return_value=dict(
            choices=[choice], usage={'total_tokens':9})))

        async def accept(request):
            self.bearer = request.headers['X-WebOS-Turn']
            return web.json_response(getattr(self, 'receipt', {}), status=self.accept_status)

        async def abort(request):
            return web.json_response(dict(status='stopped'))

        self.receipt = dict(status='started', generationCreatedAt=100, conversationId=self.thread, streamId=self.thread)
        self.accept_status = 200
        upstream = web.Application()
        upstream.router.add_post('/api/agents/chat/Qwen', accept)
        upstream.router.add_post('/api/agents/chat/abort', abort)
        local = TestServer(upstream, host='127.0.0.1')
        await local.start_server()
        self.addAsyncCleanup(local.close)
        self.enterContext(patch.dict(sso.AIChat.proxy.__globals__, UPSTREAM=str(local.make_url('/')).rstrip('/')))
        client = gateway.http = ClientSession(cookie_jar=DummyCookieJar(), timeout=ClientTimeout(total=5))
        self.addAsyncCleanup(client.close)
        app = web.Application()
        app.router.add_post('/internal-ai-chat/v1/chat/completions', gateway.complete)
        app.router.add_get('/ai-chat/webos-tools', gateway.browser_tools.connect)
        app.router.add_post('/ai-chat/api/agents/chat/Qwen', gateway.proxy)
        app.router.add_post('/ai-chat/api/agents/chat/abort', gateway.proxy)
        self.site = TestServer(app, host='127.0.0.1')
        await self.site.start_server()
        self.addAsyncCleanup(self.site.close)
        self.socket = await self.open_socket()

    def headers(self, token='synthetic'):
        return {'Cookie': sso.COOKIE+'='+token, 'Origin':self.gateway.origin}

    async def open_socket(self, token='synthetic'):
        socket = await self.gateway.http.ws_connect(
            self.site.make_url('/ai-chat/webos-tools?thread='+self.thread), headers=self.headers(token))
        self.addAsyncCleanup(socket.close)
        return socket

    async def submit(self, token='synthetic', extra=None, **overrides):
        body = dict(clientRequestId=uid(), conversationId=self.thread, sender='User',
                    parentMessageId=uid(), messageId=uid(), text=REQUEST, model=ai_chat.MODEL,
                    isCreatedByUser=True, isContinued=False, isRegenerate=False, error=False,
                    endpoint='Qwen', isTemporary=False, resendFiles=True)
        body.update(overrides)
        async with self.gateway.http.post(self.site.make_url('/ai-chat/api/agents/chat/Qwen'),
                headers=self.headers(token) | (extra or {}), json=body) as response:
            self.assertEqual(response.status, self.accept_status)
            await response.read()
        return self.bearer

    async def complete(self, bearer, *, thread=None, text=REQUEST, latest=None, **overrides):
        body = dict(model=ai_chat.MODEL, messages=[{'role':'assistant','content':'Private history'},
                    latest or {'role':'user','content':text}])
        body.update(overrides)
        headers = {'Authorization':'Bearer '+bearer+'.'+(thread or self.thread)}
        async with self.gateway.http.post(self.site.make_url('/internal-ai-chat/v1/chat/completions'),
                headers=headers, json=body) as response:
            self.assertEqual(response.status,200)
            result = await response.text()
            self.assertNotIn('UNTRUSTED',result)
            return json.loads(result)

    async def denied(self, bearer, **options):
        response = await self.complete(bearer, **options)
        self.assertEqual(response['choices'][0]['message']['content'], browser_tools.NO_CONVERSION)
        self.assertEqual(response['usage'], {})

    async def pending(self, bearer, **options):
        task = asyncio.create_task(self.complete(bearer, **options))
        offer = await self.socket.receive_json(timeout=2)
        self.assertEqual(offer['action'],'list')
        self.assertFalse(task.done())
        await self.socket.send_json(dict(id=offer['id'], conversionGeneration=offer['conversionGeneration'], result=listing()))
        execute = await self.socket.receive_json(timeout=2)
        self.assertEqual(execute['request']['args'],ARGS)
        self.assertEqual(execute['request']['turn'],offer['request']['turn'])
        self.assertFalse(task.done())
        return task,execute

    async def withdraw(self, execute):
        cancel = await self.socket.receive_json(timeout=2)
        self.assertEqual(cancel,dict(type='cancel-convert', id=execute['id'], conversionGeneration=execute['conversionGeneration'], thread=self.thread, revision='7'))
        await self.socket.send_json(dict(id=execute['id'], conversionGeneration=execute['conversionGeneration'], result={'status':'prepared'}))

    async def abort(self, epoch):
        async with self.gateway.http.post(self.site.make_url('/ai-chat/api/agents/chat/abort'),
                headers=self.headers(), json=dict(conversationId=self.thread, generationCreatedAt=epoch)) as response:
            self.assertEqual(response.status, 200)

    async def test_authenticated_stop_and_socket_withdrawal_in_either_order(self):
        for browser_first in (False, True):
            self.receipt['generationCreatedAt'] += 1
            task, execute = await self.pending(await self.submit())
            epoch = execute['conversionGeneration']
            self.assertEqual(epoch, self.receipt['generationCreatedAt'])
            if browser_first:
                await self.socket.send_json(dict(id=execute['id'], result=None,
                                                conversionGeneration=epoch, reviewWithdrawn=True))
            else:
                await self.abort(epoch)
                await self.withdraw(execute)
            with self.assertRaises(ServerDisconnectedError):
                await task
            if browser_first:
                await self.abort(epoch)
        self.settle.assert_not_called()
        self.receipt['generationCreatedAt'] += 1
        task, execute = await self.pending(await self.submit())
        await self.abort(epoch)
        await self.socket.send_json(dict(id=execute['id'], result=dict(status='prepared'),
                                        conversionGeneration=execute['conversionGeneration']))
        self.assertIn('options are ready', str(await task))
        self.settle.assert_called_once()

    async def test_missing_receipt_and_legacy_or_wrong_generation_do_not_generate(self):
        stopped = await self.submit()
        await self.abort(self.receipt['generationCreatedAt'])
        await self.denied(stopped)
        self.receipt['generationCreatedAt'] += 1
        self.receipt['status'] = 'resumed'
        await self.denied(await self.submit())
        self.receipt['status'] = 'started'
        for marker in ({}, {'conversionGeneration': 99}, {'conversionGeneration': True}):
            task = asyncio.create_task(self.denied(await self.submit()))
            offer = await self.socket.receive_json(timeout=2)
            await self.socket.send_json(dict(id=offer['id'], result=listing(), **marker))
            await task
        self.generate.assert_not_called()
        task, execute = await self.pending(await self.submit())
        await self.socket.send_json(dict(id=execute['id'], result=dict(status='prepared'), conversionGeneration=99))
        self.assertNotIn('options are ready', str(await task))
        self.generate.assert_called_once()

    async def test_exact_turn_only_and_no_duplicate(self):
        client, message = uid(),uid()
        bearer = await self.submit(clientRequestId=client,messageId=message)
        self.assertNotIn(REQUEST, repr(self.gateway.turns[bearer]))
        task, execute = await self.pending(bearer)
        await self.denied(bearer)
        await self.denied(await self.submit(clientRequestId=client,messageId=message))
        await self.socket.send_json(dict(id=execute['id'], conversionGeneration=execute['conversionGeneration'], result={'status':'prepared'}))
        response = await task
        self.assertIn('options are ready',response['choices'][0]['message']['content'])
        self.assertEqual(response['usage'],{'total_tokens':9})
        await self.denied(await self.submit(clientRequestId=client))
        await self.denied(await self.submit(messageId=message))
        self.generate.assert_called_once()
        self.assertNotIn('Private history',json.dumps(self.generate.call_args.args[1]))
        self.assertEqual(sum('_worker' in c.args[-1] for c in self.settle.call_args_list),1)

    async def test_non_direct_submissions_and_unbound_provider_never_list(self):
        for changed in (
            dict(conversationId='new'),dict(conversationId=uid()),dict(isTemporary=True),
            dict(webosFileDraft=uid()), dict(extra={'X-WebOS-Tool-Draft':uid()}),
            dict(files=[{}]),dict(attachments=[{}]),dict(tools=['x']),dict(manualSkills=['x']),
            dict(sender='System'),dict(isCreatedByUser=False),dict(messageId='wrong'),dict(clientRequestId=None),
            dict(endpoint='other'),dict(parentMessageId='wrong'),dict(parentMessageId=None),
            dict(isContinued=True),dict(isRegenerate=True),dict(editedContent={}),dict(isEdited=True),
            dict(compact=True),dict(addedConvo=True),dict(overrideConvoId=uid()),dict(responseMessageId=uid()),
            dict(scheduledTaskId=uid()),dict(scheduleConfigRevision=0),dict(recoverySteerId=uid()),
            dict(text='Different text'),dict(text=REQUEST.lower()),dict(text=REQUEST+' '),
        ):
            with self.subTest(changed=list(changed)):
                await self.denied(await self.submit(**changed))
        for options in (
            dict(thread=uid()),dict(text='Different text'),dict(text=REQUEST.lower()),
            dict(latest=dict(role='system',content=REQUEST)),
            dict(latest=dict(role='user',content=REQUEST,attachments=[{}])),
            dict(tool_choice='auto'),dict(model='qwen4-test-gpu'),dict(model=ai_chat.MODEL+'-compact'),
        ):
            with self.subTest(options=list(options)):
                bearer = await self.submit()
                await self.denied(bearer,**options)
                await self.denied(bearer)
        self.gateway.wordcraft.access.context.return_value = [dict(mode='read')]
        await self.denied(await self.submit())
        self.record.clear()
        await self.denied(await self.submit())
        self.generate.assert_not_called()
        self.gateway.wordcraft.prepare.assert_not_called()

    async def test_replacement_launch_socket_and_temporary_ambiguity(self):
        g = self.gateway
        other = sso.Grant(self.grant.subject,self.grant.name,self.grant.sid,self.grant.expires)
        g.sessions['other'] = other
        self.assertIsNone(g.browser_tools.conversion_origin(other,self.thread))
        await self.denied(await self.submit(token='other'))
        bearer = await self.submit()
        second = await self.open_socket()
        await second.close()
        await self.denied(bearer)
        before = await self.submit()
        await self.socket.close()
        late = await self.submit()
        self.socket = await self.open_socket()
        await self.denied(before)
        await self.denied(late)
        bearer = await self.submit()
        g.sessions['synthetic'] = other
        await self.denied(bearer)
        self.generate.assert_not_called()

    async def test_latest_only_expired_and_failed_origin(self):
        bearer = await self.submit()
        await self.submit(text='What time is it?')
        await self.denied(bearer)
        bearer = await self.submit()
        self.gateway.turns[bearer][5].expires = time.monotonic()
        await self.denied(bearer)
        self.accept_status = 409
        await self.denied(await self.submit())
        self.generate.assert_not_called()

    async def test_stop_withdraws_and_no_late_activity(self):
        task,execute = await self.pending(await self.submit())
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        await self.withdraw(execute)
        next_task,next_execute = await self.pending(await self.submit())
        await self.socket.send_json(dict(id=next_execute['id'], conversionGeneration=next_execute['conversionGeneration'], result={'status':'cancelled'}))
        self.assertIn('cancelled',str(await next_task))
        self.assertEqual(self.generate.call_count,2)

    async def test_revoke_during_generation_never_executes(self):
        entered, release = threading.Event(), threading.Event()
        result = self.generate.return_value

        def wait(*args):
            entered.set()
            if not release.wait(3):
                raise AssertionError('Synthetic model gate timed out')
            return result

        self.generate.side_effect = wait
        bearer = await self.submit()
        task = asyncio.create_task(self.complete(bearer))
        try:
            offer = await self.socket.receive_json(timeout=2)
            self.assertEqual(offer['action'],'list')
            await self.socket.send_json(dict(id=offer['id'], conversionGeneration=offer['conversionGeneration'], result=listing()))
            self.assertTrue(await asyncio.to_thread(entered.wait,2))
            self.gateway.sessions.clear()
        finally:
            release.set()
        response = await task
        self.assertEqual(response['choices'][0]['message']['content'],browser_tools.NO_CONVERSION)
        self.assertEqual(response['usage'],{'total_tokens':9})
        self.generate.assert_called_once()
        self.settle.assert_called_once()
        with self.assertRaises(TimeoutError):
            await self.socket.receive(timeout=.1)

    async def test_mid_confirmation_revoke_or_new_turn(self):
        for mode in ('new','policy','session'):
            with self.subTest(mode=mode):
                task,execute = await self.pending(await self.submit())
                if mode=='new':
                    await self.submit(text='Another request')
                elif mode=='session':
                    self.gateway.sessions.clear()
                else:
                    self.gateway.assistant.tools.return_value = dict(applications=False,calculator=False,revision='8')
                await self.withdraw(execute)
                self.assertNotIn('options are ready',str(await task))
                self.gateway.assistant.tools.return_value = dict(applications=True,calculator=False,revision='7')
        self.assertEqual(self.generate.call_count,3)
