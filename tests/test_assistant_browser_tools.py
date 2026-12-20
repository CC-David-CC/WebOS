"""Offline socket checks using two session identities. No provider or model calls."""
import asyncio
import threading
import time
import unittest
import uuid
from types import SimpleNamespace
from aiohttp import web, WSServerHandshakeError
from aiohttp.test_utils import TestClient, TestServer
from webos_compute.browser_tools import BrowserTools, instruction


class DesktopRPC(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.thread = str(uuid.uuid4())
        self.actor = dict(subject='user', sid='session', scope='user/'+self.thread)
        self.policy = dict(revision='v1', calculator=True, applications=False)
        session = SimpleNamespace(subject='user',sid='session',expires=time.monotonic()+100)
        gateway = SimpleNamespace(origin='https://desktop.invalid',sessions={'fixture':session},
                                  lock=threading.Lock(),active=lambda grant: True,
                                  assistant=SimpleNamespace(tools=lambda *args:dict(self.policy)))
        self.bridge = BrowserTools(gateway, 'test-cookie')
        app = web.Application()
        app.router.add_get('/tools', self.bridge.connect)
        app.on_shutdown.append(self.bridge.close)
        self.client = TestClient(TestServer(app))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    async def connect(self, token='fixture', origin='https://desktop.invalid'):
        return await self.client.ws_connect('/tools?thread='+self.thread, headers={
            'Origin':origin, 'Cookie':'test-cookie='+token})

    async def list_actions(self, socket):
        future = asyncio.create_task(asyncio.to_thread(self.bridge.discover, self.actor))
        message = await socket.receive_json(timeout=3)
        self.assertEqual((message['thread'],message['action']), (self.thread,'list'))
        self.turn = message['request']['turn']
        calc = dict(appId='calculator', id='calculate', windowId='new',
                    parameters={'type':'object','properties':{'expression':{'type':'string'}}})
        await socket.send_json(dict(id=message['id'], result=dict(id='snapshot',commands=[
            calc, dict(calc,appId='files',id='inspect-folder')])))
        return await future

    async def test_conversion_requires_live_unique_grant_and_withdraws_one_offer(self):
        from hashlib import sha256
        from webos_compute.browser_tools import ConversionReview, NO_CONVERSION, _conversion_schema
        self.policy.update(applications=True)
        socket = await self.connect()
        target = ('Audio/test.wav','flac')
        args = dict(path=target[0],format='flac',revision=7)
        for fault in ('ok','revoke','stop','changed','lost','revoked-reply'):
            live = True
            pending = asyncio.create_task(asyncio.to_thread(
                self.bridge.conversion_action,self.actor,target,ConversionReview(lambda:live,time.monotonic()+90,100)))
            query = await socket.receive_json(timeout=2)
            self.assertEqual(query['action'],'list')
            key = str(uuid.uuid4())
            digest = sha256((key+chr(0)+target[0]).encode()).hexdigest()
            command = dict(appId='files',id='review-convert',windowId='2',
                           description='PRIVATE',parameters=_conversion_schema())
            snapshot = dict(id=key,conversionConsent=1,conversionWrapper=1,commands=[command],
                            convertOffers=[dict(index=0,revision=7,digest=digest)])
            await socket.send_json(dict(id=query['id'],conversionGeneration=100,result=snapshot))
            (_,invoke), = (await pending).values()
            if fault == 'changed':
                self.policy['revision'] += 'x'
            if fault == 'lost':
                live = False
            answer = asyncio.create_task(asyncio.to_thread(invoke,args))
            if fault in ('changed','lost'):
                self.assertEqual(await answer,NO_CONVERSION)
                continue
            sent = await socket.receive_json(timeout=2)
            self.assertEqual(sent['action'],'execute')
            self.assertEqual(sent['request'],dict(turn=query['request']['turn'],id=key,index=0,args=args))
            if fault in ('revoke','revoked-reply'):
                self.policy.update(applications=False,revision=self.policy['revision']+'r')
            if fault == 'stop':
                live = False
            if fault in ('stop','revoke'):
                cancel = await socket.receive_json(timeout=3)
                self.assertEqual(cancel,dict(type='cancel-convert',conversionGeneration=100,id=sent['id'],revision=sent['revision'],thread=self.thread))
            await socket.send_json(dict(id=sent['id'],conversionGeneration=100,result={'status':'prepared'}))
            self.assertEqual('options are ready' in await answer,fault=='ok')
            self.policy.update(applications=True)
            self.assertEqual(await asyncio.to_thread(invoke,args),NO_CONVERSION)
        await socket.close()

    async def test_handshake(self):
        for kwargs in [dict(token='wrong'),dict(origin='https://other.invalid')]:
            with self.assertRaises(WSServerHandshakeError):
                await self.connect(**kwargs)
        self.policy['calculator'] = False
        with self.assertRaises(WSServerHandshakeError):
            await self.connect()

    async def test_document_consent_negotiates_per_snapshot_and_preserves_indices(self):
        self.policy.update(applications=True)
        socket = await self.connect()
        specs = [('document-editor','inspect'), ('spreadsheet','read-cell'), ('text','inspect-document'),
                 ('weather','forecast'), ('calculator','calculate'), ('files','inspect-folder')]
        commands = [dict(appId=a, windowId=str(i+1), id=c, parameters=dict(type='object',properties={}))
                    for i,(a,c) in enumerate(specs)]
        commands[-1]['parameters']['properties'] = {'query':dict(type='string')}
        async def tools(**fields):
            future = asyncio.create_task(asyncio.to_thread(self.bridge.discover, self.actor))
            message = await socket.receive_json(timeout=3)
            await socket.send_json(dict(id=message['id'], result=dict(id='snap',commands=commands, **fields)))
            return await future

        ordinary = {f'browser_{a}_{c}_{i}' for i,(a,c) in enumerate(specs) if i>=3}
        for marker in ({}, *(dict(documentConsent=x) for x in [True,False,1.0,None,'1',[],{},0,2,-1])):
            self.assertEqual(set(await tools(**marker)),ordinary)
        self.assertEqual(set(await tools(documentConsent=1)), {f'browser_{a}_{c}_{i}' for i,(a,c) in enumerate(specs)})
        actions = await tools()
        self.assertEqual(set(actions),ordinary)
        run = actions['browser_calculator_calculate_4'][1]
        answer = asyncio.create_task(asyncio.to_thread(run,dict(expression='6*7')))
        execution = await socket.receive_json(timeout=3)
        self.assertEqual(execution['request']['index'],4)
        await socket.send_json(dict(id=execution['id'],result=dict(expression='6*7',result=42)))
        self.assertIn('42',await answer)
        self.policy.update(applications=False)
        self.assertEqual(set(await tools(documentConsent=1)),{'browser_calculator_calculate_4'})
        await socket.close()

    async def test_pending_document_result_cannot_cross_a_reconnect(self):
        self.policy.update(applications=True)
        socket = await self.connect()
        future = asyncio.create_task(asyncio.to_thread(self.bridge.discover, self.actor))
        message = await socket.receive_json(timeout=3)
        command = dict(appId='document-editor',id='inspect',windowId='7',parameters={'type':'object'})
        await socket.send_json(dict(id=message['id'],result=dict(id='snapshot',documentConsent=1,commands=[command])))
        run = (await future)['browser_document-editor_inspect_0'][1]
        answer = asyncio.create_task(asyncio.to_thread(run,{}))
        pending = await socket.receive_json(timeout=3)
        self.assertEqual(pending['action'],'execute')
        await socket.close()
        replacement = await self.connect()
        await replacement.send_json(dict(id=pending['id'],result={'text':'wrong target'}))
        self.assertIn('interrupted',await asyncio.wait_for(answer,3))
        self.assertIn('interrupted',await asyncio.to_thread(run,{}))
        await replacement.close()

    async def test_scoped_browser_result(self):
        socket = await self.connect()
        for change in [dict(sid='other'),dict(subject='other'),dict(scope='user/'+str(uuid.uuid4()))]:
            self.assertEqual(await asyncio.to_thread(self.bridge.discover,dict(self.actor,**change)),{})
        actions = await self.list_actions(socket)
        self.assertEqual(len(actions),1)
        self.assertIn('2+2',instruction(actions))
        (_, invoke), = actions.values()
        for revoke in (False, True):
            future = asyncio.create_task(asyncio.to_thread(invoke,dict(expression='2+2')))
            message = await socket.receive_json(timeout=3)
            self.assertEqual(message['request'],dict(id='snapshot',turn=self.turn,index=0,args=dict(expression='2+2')))
            if revoke:
                self.policy.update(calculator=False,revision='v2')
            await socket.send_json(dict(id=message['id'],result=dict(result=4)))
            self.assertEqual('result": 4' in await future, not revoke)
        self.policy.update(calculator=True, revision='v3')
        self.assertIn('interrupted',await asyncio.to_thread(invoke,{}))
        await socket.close()

    async def test_weather_listing_is_not_approval_and_revocation_discards_a_late_result(self):
        socket = await self.connect()
        command = dict(appId='weather', id='forecast', windowId='new',
                       parameters=dict(type='object', properties=dict(city=dict(type='string'))))

        async def listed():
            future = asyncio.create_task(asyncio.to_thread(self.bridge.discover, self.actor))
            query = await socket.receive_json(timeout=2)
            self.assertEqual(query['action'], 'list')
            await socket.send_json(dict(id=query['id'], result=dict(id='offer', commands=[command])))
            return await future, query['request']['turn']

        # A browser advertising an action cannot turn on the account's permission.
        self.assertEqual((await listed())[0], {})
        self.policy.update(applications=True, revision='v2')
        for error in ['Weather request was not approved.', 'Command was not approved.', 'Weather request cancelled.', None]:
            actions, turn = await listed()
            run = actions['browser_weather_forecast_0'][1]
            task = asyncio.create_task(asyncio.to_thread(run, dict(city='Cedartown, GA')))
            request = await socket.receive_json(timeout=2)
            self.assertEqual(request['action'], 'execute')
            self.assertEqual(request['request'], dict(id='offer', index=0, turn=turn, args=dict(city='Cedartown, GA')))
            if error:
                result = dict(error=error, choices=['PRIVATE'])
            else:
                self.policy.update(applications=False, revision='v3')
                result = dict(choices=['PRIVATE'])
            await socket.send_json(dict(id=request['id'], result=result))
            self.assertEqual(await asyncio.wait_for(task, 2), error or 'Weather request interrupted. No forecast was returned.')
        self.assertEqual((await listed())[0], {})
        await socket.close()

    async def test_disconnect_and_ambiguous_window(self):
        first = await self.connect()
        actions = await self.list_actions(first)
        (_, invoke), = actions.values()
        second = await self.connect()
        self.assertEqual(await asyncio.to_thread(self.bridge.discover,self.actor),{})
        await first.close()
        self.assertIn('interrupted',await asyncio.to_thread(invoke,{}))
        await second.close()

    async def test_first_turn_waits_for_exact_draft_and_checks_saved_policy(self):
        draft = str(uuid.uuid4())
        actor = dict(self.actor,tool_draft=draft)
        waiter = asyncio.create_task(self.bridge.wait_for_connection(actor))
        saved = await self.connect()
        await asyncio.sleep(0.01)
        self.assertFalse(waiter.done())
        socket = await self.client.ws_connect('/tools?draft='+draft, headers={
            'Origin':'https://desktop.invalid', 'Cookie':'test-cookie=fixture'})
        self.assertTrue(await waiter)
        self.assertEqual(self.bridge.waiters,{})
        future = asyncio.create_task(asyncio.to_thread(self.bridge.discover,actor))
        message = await socket.receive_json(timeout=2)
        self.assertEqual(message['thread'],'draft/'+draft)
        await socket.send_json(dict(id=message['id'],result=dict(id='snapshot',commands=[
            dict(appId='calculator',id='calculate',parameters={'type':'object'})])))
        actions = await future
        self.assertEqual(len(actions),1)
        self.bridge.gateway.assistant.tools = lambda sub,app,key: dict(
            self.policy,calculator=key=='default')
        (_,invoke), = actions.values()
        self.assertIn('interrupted',await asyncio.to_thread(invoke,{}))
        await saved.close()
        await socket.close()

    async def test_wait_timeout_and_denial(self):
        self.assertFalse(await self.bridge.wait_for_connection(self.actor,timeout=0.025))
        self.assertEqual(self.bridge.waiters,{})
        self.policy.update(calculator=False)
        self.assertFalse(await asyncio.wait_for(self.bridge.wait_for_connection(self.actor),0.5))
        self.assertEqual(self.bridge.waiters,{})


    async def draft_listing(self, result=None, pending=False):
        self.policy.update(applications=True)
        draft = str(uuid.uuid4())
        actor = dict(self.actor, tool_draft=draft)
        socket = await self.client.ws_connect('/tools?draft='+draft, headers={
            'Origin':'https://desktop.invalid', 'Cookie':'test-cookie=fixture'})
        future = asyncio.create_task(asyncio.to_thread(self.bridge.discover, actor))
        message = await socket.receive_json(timeout=2)
        self.assertNotIn('listingProof', message)
        command = dict(appId='files', id='inspect-folder', windowId='new',
                       parameters=dict(type='object', properties={'query':dict(type='string')}))
        await socket.send_json(dict(id=message['id'], result=dict(id='snapshot', commands=[command])))
        (_, invoke), = (await future).values()
        future = asyncio.create_task(asyncio.to_thread(invoke, dict(query='private')))
        execute = await socket.receive_json(timeout=2)
        self.assertIs(execute['listingProof'], True)
        self.assertRegex(execute['id'], '^[0-9a-f]{32}$')
        claim = dict(type='claim-listing', id=execute['id'], draft='draft/'+draft)
        answer = dict(id=execute['id'], result=result if result is not None else
                      dict(directory='', revision=7, total=1, entries=[
                          dict(path='private.txt', name='private.txt', directory=False)]))
        if pending:
            return claim, socket, answer, future
        await socket.send_json(answer)
        response = await asyncio.wait_for(future, 2)
        await socket.close()
        if result is None:
            self.assertIn('private.txt',response)
            self.assertNotIn('private',repr(vars(self.bridge._listings[claim['id']])))
        return claim

    async def claim(self, socket, claim, accepted):
        await socket.send_json(claim)
        ack = await socket.receive_json(timeout=2)
        self.assertEqual(ack,dict(type='listing-claim', id=claim['id'], thread=self.thread,
                                  accepted=accepted, revision='v1' if accepted else ''))

    async def test_draft_listing_once_only_then_new_commands(self):
        claim = await self.draft_listing()
        saved = await self.connect()
        await self.claim(saved, claim, True)
        await self.claim(saved, claim, False)
        self.assertEqual(self.bridge._listings,{})
        self.assertTrue(await self.list_actions(saved))
        await saved.close()
        saved = await self.connect()
        await self.claim(saved, claim, False)
        await saved.close()

    async def test_wrong_redirect_or_draft_burns_proof(self):
        for wrong in ('thread','draft','id','late','ambiguous','expired','cookie','grant','subject','sid'):
            with self.subTest(wrong=wrong):
                claim = await self.draft_listing()
                original = self.thread
                gateway = self.bridge.gateway
                grant = gateway.sessions['fixture']
                token = 'fixture'
                if wrong == 'thread':
                    self.thread = str(uuid.uuid4())
                elif wrong == 'expired':
                    self.bridge._listings[claim['id']].expires = time.monotonic()
                elif wrong == 'cookie':
                    token = 'alias'
                    gateway.sessions[token] = grant
                elif wrong in ('grant','subject','sid'):
                    gateway.sessions[token] = SimpleNamespace(**vars(grant))
                    if wrong != 'grant':
                        setattr(gateway.sessions[token], wrong, 'different')
                socket = await self.connect(token=token)
                if wrong == 'ambiguous':
                    other = await self.connect()
                if wrong == 'late':
                    await self.list_actions(socket)
                request = dict(claim,draft='draft/'+str(uuid.uuid4())) if wrong=='draft' else claim
                if wrong == 'id':
                    request = dict(claim,id='a'*32)
                await self.claim(socket, request, False)
                self.assertNotIn(claim['id'], self.bridge._listings)
                await socket.close()
                if wrong == 'ambiguous':
                    await other.close()
                self.thread = original
                gateway.sessions['fixture'] = grant
                again = await self.connect()
                await self.claim(again, claim, False)
                await again.close()

    async def test_listing_grant_rechecked_at_both_scopes(self):
        gateway = self.bridge.gateway
        original = gateway.assistant.tools
        for key in ('default',self.thread,'session','removed'):
            with self.subTest(key=key):
                claim = await self.draft_listing()
                saved = await self.connect()
                grant = gateway.sessions['fixture']
                if key == 'session':
                    gateway.active = lambda grant:False
                elif key == 'removed':
                    gateway.sessions.clear()
                else:
                    gateway.assistant.tools = lambda sub,app,scope: dict(
                        self.policy, revision='v2' if scope==key else 'v1')
                await self.claim(saved,claim,False)
                await saved.close()
                gateway.sessions['fixture'] = grant
                gateway.active = lambda grant:True
                gateway.assistant.tools = original

    async def test_failed_listing_never_authorizes(self):
        row = dict(path='private.txt', name='private.txt', directory=False)
        for failed in [dict(status='cancelled'),dict(error='Files request cancelled.'),
                       dict(directory='', revision=7, total=0, entries=[]),
                       dict(directory='', revision=7, total=2, entries=[row,row]),
                       dict(directory='', revision=7, total=1, entries=[row], status='denied'),
                       dict(directory='', revision=7, total=1, entries=[
                           dict(path='other.txt', name='other.txt', directory=False)])]:
            claim = await self.draft_listing(result=failed)
            self.assertNotIn(claim['id'],self.bridge._listings)
            saved = await self.connect()
            await self.claim(saved, claim, False)
            await saved.close()
        claim, socket, _, future = await self.draft_listing(pending=True)
        saved = await self.connect()
        await self.claim(saved,claim,False)
        await socket.close()
        self.assertIn('interrupted', await future)
        await saved.close()

    async def test_reconnected_draft_discards_previous_listing(self):
        claim = await self.draft_listing()
        nonce = claim['draft'].split('/')[1]
        replacement = await self.client.ws_connect('/tools?draft='+nonce, headers={
            'Origin':'https://desktop.invalid', 'Cookie':'test-cookie=fixture'})
        saved = await self.connect()
        await self.claim(saved,claim,False)
        await replacement.close()
        await saved.close()

    async def test_saved_disconnect_or_transient_ambiguity_burns_unused_claim(self):
        for overlap in (False, True):
            with self.subTest(overlap=overlap):
                claim = await self.draft_listing()
                first = await self.connect()
                if overlap:
                    other = await self.connect()
                    await other.close()
                    await self.claim(first, claim, False)
                await first.close()
                second = await self.connect()
                await self.claim(second, claim, False)
                await second.close()
                self.assertFalse(self.bridge._listings)

    async def test_unrelated_sockets_do_not_consume_first_saved_connection(self):
        claim = await self.draft_listing()
        self.bridge.gateway.sessions['other'] = SimpleNamespace(
            subject='other', sid='s2', expires=time.monotonic()+60)
        other = await self.connect(token='other')
        await other.close()
        destination = self.thread
        self.thread = str(uuid.uuid4())
        unrelated = await self.connect()
        await unrelated.close()
        self.thread = destination
        saved = await self.connect()
        await self.claim(saved, claim, True)
        await saved.close()

    async def test_listing_bound_and_shutdown(self):
        self.bridge.loop = asyncio.get_running_loop()
        for i in range(513):
            self.bridge._reserve(str(i), str(i), b'target', b'fixture')
            if i % 32 == 0:
                await asyncio.sleep(0)
        self.assertEqual(len(self.bridge._listings),512)
        self.assertNotIn('0',self.bridge._listings)
        latest = self.bridge._listings['512']
        await self.bridge.close(None)
        self.assertEqual(self.bridge._listings,{})
        self.assertTrue(latest.timer.cancelled())
        self.assertFalse(await latest.approved)

    async def test_close_during_final_authorization(self):
        for revoked in (False, True):
            with self.subTest(revoked=revoked):
                self.policy['revision'] = 'v1'
                claim, socket, answer, future = await self.draft_listing(pending=True)
                entered, release = threading.Event(), threading.Event()
                def tools(sub, app, key):
                    if key == 'default' and not entered.is_set():
                        entered.set()
                        release.wait(3)
                    return dict(self.policy)
                self.bridge.gateway.assistant.tools = tools
                try:
                    await socket.send_json(answer)
                    self.assertTrue(await asyncio.to_thread(entered.wait,2))
                    await socket.close()
                    saved = await self.connect()
                    await saved.send_json(claim)
                    async with asyncio.timeout(1):
                        while not self.bridge._listings[claim['id']].claimed:
                            await asyncio.sleep(0.005)
                    if revoked:
                        self.policy['revision']='revoked'
                finally:
                    release.set()
                ack = await saved.receive_json(timeout=2)
                self.assertIs(ack['accepted'],not revoked)
                self.assertEqual(ack['revision'],'' if revoked else 'v1')
                await future
                await saved.close()


class ExplicitPlot(unittest.TestCase):
    def test_unique_graph_target(self):
        from webos_compute.browser_tools import requested_plot
        spec = ({'function':{'parameters':{'properties':{'expression':{}}}}}, None)
        key = 'browser_calculator_plot_1'
        actions = {key:spec, 'browser_calculator_calculate_0':spec}
        self.assertEqual(requested_plot('Plot cos(x) in the same Calculator.', actions), key)
        self.assertEqual(requested_plot('Please graph y = x^2', actions), key)
        for text in ['Calculate sin(x)', 'Explain how to plot x', 'Plot prices', 'Plot x without using tools']:
            self.assertIsNone(requested_plot(text, actions))
        self.assertIsNone(requested_plot('Plot x', {}))
        self.assertIsNone(requested_plot('Plot x', {**actions,'browser_calculator_plot_2':spec}))

    def test_readable_calculator_receipts(self):
        from webos_compute.browser_tools import calculator_summary as summary
        args = {'expression':'2+2'}
        self.assertEqual(summary('calculate', args, dict(args,result=4)), 'Calculator shows `2+2 = 4`.')
        self.assertIsNone(summary('calculate', args, dict(args,result=4,error='cancelled')))
        self.assertIsNone(summary('calculate', args, dict(expression='1+2',result=3)))
        self.assertIsNone(summary('plot', args, dict(args,status='pending')))
        plot = {'expression':'sin(x)'}
        self.assertEqual(summary('plot', plot, dict(plot,status='plotted')), 'Calculator plotted `sin(x)`.')


class Forecast(unittest.TestCase):
    def test_forecast_guidance_and_unambiguous_receipts(self):
        from webos_compute.browser_tools import weather_summary
        spec = {'function':{'parameters':{'properties':{'city':{}}}}}
        name = 'browser_weather_forecast_0'
        self.assertNotIn('forecast', instruction({}))
        self.assertIn(name, instruction({name:(spec,None)}))
        choices = ['Portland, ME, US', 'Portland, OR, US']
        text = weather_summary(dict(choices=choices))
        for part in ['Which place', *choices]:
            self.assertIn(part, text)
        data = dict(place='Portland, ME, US', provider='open-meteo', timezone='America/New_York', stale=False,
                    current=dict(time='2026-12-16T13:00:00Z', temperatureC=5, summary='partly'),
                    daily=[dict(date='2026-12-17', summary='snow', minC=-1, maxC=1)],
                    coordinates='PRIVATE')
        text = weather_summary(data)
        for part in [choices[0], '08:00 local time', 'Partly cloudy', '5 °C (41 °F)', 'snow', 'open-meteo']:
            self.assertIn(part, text)
        self.assertNotIn('PRIVATE', text)
        self.assertIn('Cached', weather_summary(dict(data, stale=True)))
        self.assertIn('not approved', weather_summary(dict(error='Command was not approved.')))
        for bad in [dict(choices=['[click](PRIVATE)']),dict(data,place='x\nPRIVATE'),dict(data,timezone='../PRIVATE'),
                    dict(error='PRIVATE'),None,dict(data,current=dict(data['current'],temperatureC=float('nan')))]:
            self.assertIn('could not verify', weather_summary(bad))

    def test_forecast_preserves_named_places_and_duplicate_numbers(self):
        from webos_compute.browser_tools import weather_summary
        names = ['Mianzhu, Deyang, Sichuan, 32, CN', 'Seen (Kreis 3), ZH, CH', '6th of October City, 08, EG',
                 'Sector 3, 10, RO', 'Zürich (Kreis 11) / Seebach, ZH, CH', '‘Aiea, HI, US', 'Hawai’i Kai, HI, US',
                 'Hawaiʻi Kai, HI, US', 'Hawai‘i Kai, HI, US', 'St. John’s, NL, CA', 'Athens, ESYE31, GR',
                 'Al ‘Aqīq, 02, SA (1)', 'Al ‘Aqīq, 02, SA (2)', 'Town, 12345678, IT', 'Biel/Bienne, BE, CH']
        expected = 'Which place did you mean?\n\n' + '\n'.join('- ' + name for name in names)
        self.assertEqual(weather_summary(dict(choices=names)), expected)
        data = dict(provider='met-no', timezone='UTC', stale=False, daily=[],
                    current=dict(time='2026-12-31T21:00:00Z', temperatureC=3, summary='rain'))
        for name in names:
            self.assertTrue(weather_summary(dict(data, place=name)).startswith(name + ', '), name)

    def test_forecast_filters_invalid_entries_without_replacing_valid_choices(self):
        from webos_compute.browser_tools import weather_summary
        first, second = 'Al ‘Aqīq, 02, SA (1)', 'Al ‘Aqīq, 02, SA (2)'
        for bad in [None, [], '', 'Rome,, IT', 'Rome, 41.9, IT', '41.9028, 12.4964, IT', 'Rome, 1, 2, IT',
                    '41N,75W,US', 'Town, 52N, 4E, NL', 'N 41, W75, US', 'Town, 45, -75', 'Town, 1, 2', '123', 'Rome, 123456789, IT', 'Here 52N 4E', 'abc (0)',
                    'Town (open', 'Town (1) (2)', 'Bad\u202etext', 'City\nX', 'City\tX', 'https://example.org',
                    'www.example.invalid', 'example.invalid/x', 'Town (example.invalid)', 'Redford DUPLICATE OF https://example.org',
                    '[click](url)', 'Town // code', '/workspace/file', 'Town \x60echo\x60']:
            with self.subTest(bad=bad):
                self.assertIn('could not verify', weather_summary(dict(choices=[bad])))
                self.assertEqual(weather_summary(dict(choices=[first, bad, second])),
                                 f'Which place did you mean?\n\n- {first}\n- {second}')

    def test_weather_declines_and_cancellations_take_priority_over_forecast_fields(self):
        from webos_compute.browser_tools import weather_summary
        for error in ['Weather request was not approved.', 'Command was not approved.', 'Weather request cancelled.',
                      'A Weather request is already in progress.', 'Finish the current Weather action first.']:
            with self.subTest(error=error):
                # A denial must not display an old forecast or offer a retry.
                response = dict(error=error, place='Cedartown, GA, US', timezone='America/New_York', provider='nws',
                                stale=False, daily=[], current=dict(time='2026-12-19T12:00:00Z', temperatureC=10, summary='clear'))
                self.assertEqual(weather_summary(response), error)
        for error in ['Weather request was not approved.\nPRIVATE', 'PRIVATE', None, ['Weather request cancelled.']]:
            text = weather_summary(dict(error=error))
            self.assertIn('could not verify', text)
            self.assertNotIn('PRIVATE', text)

    def test_local_days_and_hourly_precipitation(self):
        from webos_compute.browser_tools import weather_summary
        # The last observation can predate the city's local calendar day.
        data = dict(place='Cedartown, GA, US', provider='nws', timezone='America/New_York', stale=False,
                    today='2026-12-19', tomorrow='2026-12-20', issuedAt='2026-12-20T03:15:00Z',
                    current=dict(time='2026-12-18T22:00:00-05:00', temperatureC=2, summary='clear'),
                    daily=[dict(date=f'2026-12-{19+i}', summary='cloudy', minC=-1, maxC=14,
                                precipitationProbability=chance) for i,chance in enumerate([0,70,None,100])])
        text = weather_summary(data)
        self.assertNotIn('Cached', text)
        self.assertIn('Cedartown, GA, US', text)
        self.assertIn('Dec 18, 2026 at 22:00 local time', text)
        rows = [row for row in text.splitlines() if row.startswith('- ')]
        self.assertEqual(len(rows), 4)
        for row, day, chance in zip(rows, ['Today (local), Sat, Dec 19', 'Tomorrow (local), Sun, Dec 20',
                                          'Mon, Dec 21', 'Tue, Dec 22'], ['0%', '70%', 'unavailable', '100%']):
            self.assertTrue(row.startswith('- ' + day), row)
            self.assertIn('low -1 °C (30 °F), high 14 °C (57 °F)', row)
            self.assertTrue(row.endswith('max hourly precipitation chance ' + chance + '.'), row)
        self.assertIn('Cached forecast', weather_summary(dict(data, stale=True)))
        # Leave pre-upgrade forecasts readable without guessing the local calendar or a chance.
        legacy = dict(data, daily=[dict(date='2026-12-20', summary='cloudy', minC=-1, maxC=14)])
        del legacy['today'], legacy['tomorrow']
        old = weather_summary(legacy)
        self.assertIn('- Sun, Dec 20, cloudy', old)
        self.assertNotIn('precipitation', old)
        self.assertNotIn('Tomorrow', old)

    def test_untrusted_forecast_values_and_ambiguous_names(self):
        from webos_compute.browser_tools import weather_summary
        day = dict(date='2027-01-01', summary='rain', minC=2, maxC=5)
        data = dict(place='Rome, 07, IT', provider='met-no', timezone='Europe/Rome', stale=True,
                    current=dict(time='2026-12-31T21:00:00Z', temperatureC=3, summary='rain'),
                    today='2026-12-31', tomorrow='2027-01-01', daily=[day], private='PRIVATE')
        for chance in [-1,101,3.5,False,True,float('nan'),float('inf'),'55','60%\nPRIVATE',[75],{'PRIVATE':10}]:
            with self.subTest(chance=chance):
                text = weather_summary(dict(data, daily=[dict(day, precipitationProbability=chance)]))
                self.assertIn('Tomorrow (local), Fri, Jan 01', text)
                self.assertIn('max hourly precipitation chance unavailable.', text)
                self.assertNotIn('%', text)
                self.assertNotIn('PRIVATE', text)
        for today,tomorrow in [(None,None),('2026-12-30','2027-01-01'),('2026-02-30','2027-01-01'),
                               ('20261231','2027-01-01'),('PRIVATE',['2027-01-01'])]:
            text = weather_summary(dict(data, today=today, tomorrow=tomorrow))
            self.assertIn('- Fri, Jan 01, rain', text)
            self.assertNotIn('Tomorrow', text)
            self.assertNotIn('PRIVATE', text)
        names = ['Portland, ME, US', 'Rome, 07, IT', 'São Paulo, 27, BR', 'St. John’s, NL, CA (2)']
        self.assertEqual(weather_summary(dict(choices=names)), 'Which place did you mean?\n\n' +
                         '\n'.join('- ' + name for name in names))
        for bad in [dict(data, place='45.1, -75.5'),dict(choices=['Town, 45.1, -75.5']),
                    dict(data, provider='PRIVATE'),dict(data, daily=[dict(day, summary='PRIVATE')]),
                    dict(data, daily=[dict(day, date='2027-01-01\nPRIVATE')])]:
            self.assertIn('could not verify', weather_summary(bad))


class FilesGuidance(unittest.TestCase):
    def setUp(self):
        self.bridge = BrowserTools(None, 'fixture')
        self.actor = dict(subject='alice',sid='session',scope='alice/thread')
        self.calls = []
        self.policy = dict(calculator=True,applications=True)
        self.result = None
        self.entries = []
        def dispatch(identity, action, request, ticket, saved):
            self.assertEqual(identity,('alice','session','thread'))
            if action=='list':
                return ('ticket',self.policy,dict(id='snapshot',commands=self.entries))
            self.assertEqual(ticket,'ticket')
            self.calls.append(request)
            return ('ticket',self.policy,self.result)
        self.bridge.rpc = dispatch

    def entry(self, app, command, *fields, window='new'):
        return dict(appId=app,id=command,windowId=window,description='PRIVATE INSTRUCTIONS',
                    parameters=dict(type='object',properties={field:dict(type='integer' if field=='revision' else 'string')
                                                            for field in fields}))

    def test_late_files_and_legacy_tools_keep_their_indices(self):
        self.entries.extend(self.entry('drawing',f'action-{i}') for i in range(75))
        self.entries.extend([self.entry('files','inspect-folder','query'),
                             self.entry('calculator','calculate','expression'),
                             self.entry('calculator','plot','expression'),
                             self.entry('weather','forecast','city')])
        tools = self.bridge.discover(self.actor)
        self.assertEqual(len(tools),12)
        guide = instruction(tools)
        self.assertNotIn('PRIVATE',guide)
        self.assertNotIn('review-open',guide)
        for part in ['browser_files_inspect-folder_75','Lantern','untrusted','2+2','sin(x)','forecast']:
            self.assertIn(part,guide)
        spec,run = tools['browser_files_inspect-folder_75']
        self.assertNotIn('PRIVATE',str(spec))
        name='Lantern <img> [click](bad).txt'
        entry=dict(name=name,path='Notes/'+name,directory=False,bytes='PRIVATE',contents='PRIVATE')
        self.result=dict(directory='Notes',revision=4,total=2,entries=[entry],owner='PRIVATE')
        reply=run(dict(query='Lantern'))
        self.assertEqual(self.calls[-1]['index'],75)
        self.assertEqual(self.calls[-1]['args'],{'query':'Lantern'})
        self.assertIn('1 of 2',reply)
        self.assertIn('revision 4',reply)
        for label in ['[click]','<img>','PRIVATE']:
            self.assertNotIn(label,reply)
        import json
        self.assertEqual(json.loads(reply.split('\n\n    ')[1])['entries'][0]['path'],entry['path'])
        self.policy['applications']=False
        self.assertEqual(set(self.bridge.discover(self.actor)),{
            'browser_calculator_calculate_76','browser_calculator_plot_77'})

    def test_review_outcomes_and_rejected_arguments(self):
        self.entries.extend([self.entry('files','review-open','path','revision',window='12'),
                             self.entry('files','review-open','path','revision'),
                             self.entry('files','review-move','path','revision')])
        tools=self.bridge.discover(self.actor)
        self.assertEqual(list(tools),['browser_files_review-open_0'])
        guide=instruction(tools)
        self.assertIn('numeric revision',guide)
        self.assertIn('.txt',guide)
        self.assertNotIn('inspect-folder',guide)
        _,run=tools['browser_files_review-open_0']
        args=dict(path='Notes/Lantern.txt',revision=4)
        for invalid in [dict(args,path='other.md'),dict(args,path='../other.txt'),dict(args,revision=True),
                        dict(args,revision='4'),dict(args,extra=1)]:
            run(invalid)
        self.assertFalse(self.calls)
        for status in ('opened','activated','cancelled','stale'):
            self.result=dict(status=status,path=args['path'],private='PRIVATE')
            answer=run(args)
            self.assertIn(status,answer)
            self.assertNotIn('PRIVATE',answer)
        for bad in (None,dict(status='opened',path='Notes/other.txt'),dict(error='PRIVATE')):
            self.result=bad
            answer=run(args)
            self.assertNotIn('opened',answer)
            self.assertNotIn('PRIVATE',answer)
        self.assertEqual(len(self.calls),7)
