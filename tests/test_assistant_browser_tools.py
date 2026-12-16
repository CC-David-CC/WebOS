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

    async def test_handshake(self):
        for kwargs in [dict(token='wrong'),dict(origin='https://other.invalid')]:
            with self.assertRaises(WSServerHandshakeError):
                await self.connect(**kwargs)
        self.policy['calculator'] = False
        with self.assertRaises(WSServerHandshakeError):
            await self.connect()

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
        self.entries.extend(self.entry('text',f'action-{i}') for i in range(75))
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
