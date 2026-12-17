"""Sealed local LibreChat envelopes, actual SSO and browser broker with a synthetic model."""
import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import test_ai_conversion_provider as fixture
from webos_compute import browser_tools as tools

TEXT = 'Review the open project. Do not save.'
MODEL = dict(format='codi.primitive-model/1', shape='box', width=40, depth=40, height=30,
             holeDiameter=4, holeX=1, holeY=1)
IMAGE = 'inspect-size-v1'
INSPECT = 'inspect-model-v2'
SET = 'set-parameters-v2'
DISABLED_AGENT = dict(mcp=[], web_search=False, file_search=False, execute_code=False,
                      memory=False, skills=False, artifacts='')


def listing():
    def cmd(app, name, schema):
        return dict(appId=app, id=name, windowId='2', description='Weather' if app=='weather' else 'Private name', parameters=schema)
    empty = dict(type='object', properties={}, additionalProperties=False)
    return dict(id=fixture.uid(), documentConsent=1, commands=[
        cmd('image-editor', 'inspect', empty), cmd('replicad', 'inspect', empty),
        cmd('replicad', 'set-parameters', empty), cmd('image-editor', IMAGE, empty),
        cmd('replicad', INSPECT, tools._record({})), cmd('replicad', SET, tools._SET_MODEL),
        cmd('weather', 'forecast', empty)])


class GraphicsProvider(unittest.IsolatedAsyncioTestCase):
    headers = fixture.ConversionProvider.headers
    open_socket = fixture.ConversionProvider.open_socket
    submit = fixture.ConversionProvider.submit
    complete = fixture.ConversionProvider.complete

    async def asyncSetUp(self):
        await fixture.ConversionProvider.asyncSetUp(self)
        self.gateway.wordcraft.prepare.side_effect = lambda _, messages: ({}, [{'role':'system','content':''}, *messages], None)
        self.gateway.wordcraft.access.retrieval = None
        self.receipt = dict(status='started', generationCreatedAt=100, conversationId=self.thread, streamId=self.thread)
        self.names = []

    async def begin(self, index=None, args=None, previous=None, echo=True, discrepancy=False, **start):
        self.receipt['generationCreatedAt'] += 1
        self.generate.return_value = dict(choices=[dict(message=dict(content='ordinary'))])
        bearer = await self.submit(text=TEXT, **start)
        task = asyncio.create_task(self.complete(bearer, text=TEXT, model=start.get('model', fixture.ai_chat.MODEL)))
        request = await self.socket.receive_json(timeout=2)
        self.assertEqual(request['action'], 'list')
        self.generation = request.get('reviewGeneration')
        body = listing()
        if index is not None:
            entry = body['commands'][index]
            name = f"browser_{entry['appId']}_{entry['id']}_{index}"
            call = dict(id='mock', type='function', function=dict(name=name, arguments=json.dumps(args or {})))
            self.generate.return_value = dict(choices=[dict(finish_reason='tool_calls',
                                                message=dict(content='UNTRUSTED', tool_calls=[call]))])
        reply = dict(id=request['id'], result=body)
        if echo and self.generation:
            reply['reviewGeneration'] = self.generation + int(discrepancy)
        if previous:
            reply['reviewSet'] = dict(index=5, inspection=previous)
        await self.socket.send_json(reply)
        if index is None:
            await task
            self.catalog()
            return
        execute = await self.socket.receive_json(timeout=2)
        self.assertEqual(execute['request']['index'],index)
        self.assertEqual(execute['reviewGeneration'],self.receipt['generationCreatedAt'])
        if previous:
            self.assertEqual(previous, execute['reviewInspection'])
        self.catalog()
        return task, execute['id']

    def catalog(self):
        specs = self.generate.call_args.args[1]['tools']
        self.names = [s['function']['name'] for s in specs]
        self.assertIn('browser_weather_forecast_6', self.names)
        self.assertFalse(any(n.endswith(('_0','_1','_2')) for n in self.names))
        self.assertNotIn('Private name',json.dumps(specs))

    async def finish(self, pending, result, epoch=None):
        task, key = pending
        await self.socket.send_json(dict(id=key, reviewGeneration=epoch or self.generation, result=result))
        return (await task)['choices'][0]['message']['content']

    async def test_inspect_then_confirm_one_change(self):
        pending = await self.begin(4)
        self.assertNotIn('browser_replicad_set-parameters-v2_5',self.names)
        text = await self.finish(pending, dict(model=MODEL, revision=7, dirty=False))
        self.assertIn('box',text)
        changed = dict(MODEL,width=52)
        change = await self.begin(5,dict(model=changed,revision=7),pending[1])
        self.assertIn('52',await self.finish(change,dict(model=changed,revision=8,dirty=True)))
        await self.begin(previous=pending[1])
        self.assertNotIn('browser_replicad_set-parameters-v2_5',self.names)
        self.assertEqual(self.generate.call_count,3)
        self.assertEqual(self.settle.call_count,3)

    async def test_disabled_model_spec_defaults_allow_only_the_saved_editor_review(self):
        gpu = dict(model='qwen4-test-gpu', ephemeralAgent=DISABLED_AGENT)
        await self.begin(**gpu)
        self.assertEqual(self.generation, self.receipt['generationCreatedAt'])
        self.assertIn('browser_image-editor_inspect-size-v1_3', self.names)
        result = await self.finish(await self.begin(3, **gpu), dict(width=42, height=61, dirty=False))
        self.assertIn('42 × 61', result)
        for extra in [dict(echo=False), dict(discrepancy=True), dict(files=[]), dict(manualSkills=[]),
                      dict(editedContent='edit'), dict(isRegenerate=True), dict(isContinued=True)]:
            await self.begin(**gpu, **extra)
            self.assertEqual(self.names, ['browser_weather_forecast_6'])
        # The same extra field remains outside the conversion allowlist.
        response = await self.complete(await self.submit(ephemeralAgent=DISABLED_AGENT))
        self.assertEqual(response['choices'][0]['message']['content'], tools.NO_CONVERSION)

    async def test_partial_or_active_model_spec_options_do_not_grant_review(self):
        invalid = [None, [], {}, False, dict(DISABLED_AGENT, extra=False),
                   dict(DISABLED_AGENT, mcp=['tool']), dict(DISABLED_AGENT, mcp={}),
                   dict(DISABLED_AGENT, artifacts='automatic'), dict(DISABLED_AGENT, artifacts=False)]
        for key, value in DISABLED_AGENT.items():
            invalid.append({k:v for k,v in DISABLED_AGENT.items() if k != key})
            if value is False:
                invalid.extend(dict(DISABLED_AGENT, **{key:v}) for v in (0, True, None, 'false'))
        for agent in invalid:
            with self.subTest(agent=agent):
                await self.begin(ephemeralAgent=agent)
                self.assertIsNone(self.generation)
                self.assertEqual(self.names, ['browser_weather_forecast_6'])

    async def test_old_and_unbound_brokers_keep_unrelated_tools(self):
        for options in [dict(echo=False),dict(discrepancy=True),dict(files=[{}]),dict(isRegenerate=True),
                        dict(editedContent='edit'),dict(manualSkills=['a']),dict(isContinued=True)]:
            await self.begin(**options)
            self.assertEqual(self.names,['browser_weather_forecast_6'])
        self.receipt['streamId'] = fixture.uid()
        await self.begin()
        self.assertEqual(self.names,['browser_weather_forecast_6'])

    async def test_image_output_rejects_extras_and_late_receipts(self):
        image = dict(width=300,height=400,dirty=False)
        self.assertIn('300',await self.finish(await self.begin(3), image))
        for bad in [dict(image,path='private'),dict(image,dirty=0),dict(image,width=False)]:
            self.assertEqual(await self.finish(await self.begin(3), bad),tools.NO_EDITOR)
        self.assertEqual(await self.finish(await self.begin(3),image,1),tools.NO_EDITOR)

    async def test_socket_replacement_drops_inspection(self):
        first = await self.begin(4)
        await self.finish(first,dict(model=MODEL,revision=2,dirty=False))
        await self.socket.close()
        self.socket = await self.open_socket()
        await self.begin(previous=first[1])
        self.assertNotIn('browser_replicad_set-parameters-v2_5',self.names)

    async def test_disconnect_or_28_seconds_retires_the_receipt(self):
        initial = await self.begin(4)
        await self.finish(initial, dict(model=MODEL, revision=0, dirty=False))
        with patch.object(tools, 'time', SimpleNamespace(monotonic=lambda: fixture.time.monotonic()+29)):
            await self.begin(previous=initial[1])
        self.assertNotIn('browser_replicad_set-parameters-v2_5', self.names)

    async def test_permission_change_while_prompt_pending(self):
        task, key = await self.begin(3)
        self.gateway.assistant.tools.return_value = dict(applications=False, calculator=True, revision='8')
        cancel = await self.socket.receive_json(timeout=3)
        self.assertEqual(cancel['type'], 'cancel-review')
        self.assertEqual(cancel['id'], key)
        await self.socket.send_json(dict(id=key,reviewGeneration=self.generation,
                                         result=dict(width=42,height=33,dirty=True)))
        self.assertEqual((await task)['choices'][0]['message']['content'], tools.NO_EDITOR)

    async def test_no_duplicate_generation_and_no_mutated_receipt(self):
        stable = fixture.uid()
        await self.begin(clientRequestId=stable)
        self.assertIn('browser_image-editor_inspect-size-v1_3', self.names)
        await self.begin(clientRequestId=stable)
        self.assertEqual(self.names, ['browser_weather_forecast_6'])
        first = await self.begin(4)
        await self.finish(first, dict(model=MODEL,revision=9,dirty=True))
        await self.begin(previous=first[1] + '0')
        self.assertNotIn('browser_replicad_set-parameters-v2_5', self.names)

    async def test_exact_pending_cancel(self):
        task, key = await self.begin(3)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        cancel = await self.socket.receive_json(timeout=2)
        self.assertEqual(cancel,dict(type='cancel-review',id=key,thread=self.thread,revision='7',
                                     reviewGeneration=self.generation))

    def test_exact_geometry_and_reply(self):
        for key,value in [('width',True),('depth',0),('height',float('inf')),('holeX',18),
                          ('holeDiameter',-1),('shape','mesh'),('path','private')]:
            self.assertFalse(tools._model(dict(MODEL,**{key:value})))
        self.assertFalse(tools._model(dict(MODEL,shape='cylinder',holeY=17,holeX=17)))
        args = dict(model=MODEL,revision=9)
        for reply in [dict(args,dirty=True),dict(args,revision=10,dirty=False),
                      dict(args,revision=10,model=dict(MODEL,width=41),dirty=True)]:
            self.assertFalse(tools._editor_result(SET,args,reply))
