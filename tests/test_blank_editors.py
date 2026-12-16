"""Foreground editor request checks. No inference, storage access or network."""
import asyncio
import concurrent.futures
import json
import os
from pathlib import Path
import runpy
import threading
import time
import unittest
from contextlib import nullcontext
from unittest.mock import Mock, patch
import uuid

from webos_compute import ai_chat, browser_tools as ai


ROOT = Path(__file__).resolve().parents[1]
ow = runpy.run_path(str(ROOT/'apps/open-webui/backend/open_webui/utils/webos_commands.py'))
PROMPTS = {'document-editor': 'Create an empty document.', 'spreadsheet': 'Please start a new blank spreadsheet.'}
POLICY = dict(applications=True, calculator=False, revision='1')


def uid():
    return str(uuid.uuid4())


def snapshot(app):
    return dict(id=uid(), commands=[
        dict(id='new-blank', appId=app, windowId='new', description='UNTRUSTED',
             parameters=dict(type='object', properties={}, additionalProperties=False))
    ])


def structured(name, args='{}'):
    return dict(type='function', id='call_1', function=dict(name=name, arguments=args))


def origin(prompt):
    message = dict(id=uid(), role='user', content=prompt)
    meta = dict(user_id=uid(), session_id=uid(), chat_id=uid(), message_id=uid(),
                user_message=message, user_message_id=message['id'])
    return meta, message.copy()


def render_ai(rpc, prompt, *, turn=None, draft=False, calls=None, finish='tool_calls', prior='Earlier',
              actor_id='member', check=None):
    thread = uid()
    actor = dict(subject=actor_id, sid=uid(), scope=actor_id+'/'+thread, turn=turn or uid())
    if draft:
        actor['tool_draft'] = uid()
    wordcraft = Mock()
    wordcraft.access.context.return_value = []
    wordcraft.access.assistant.options.return_value = dict(search=False, preferences=False)
    wordcraft.prepare.side_effect = lambda _, messages: ({}, [dict(role='system',content=''), *messages], None)
    broker = ai.BrowserTools(None, None)
    wordcraft.access.browser_tools = broker
    ticket = (object(), POLICY['revision'])

    def relay(identity, action, request, actual_ticket, saved, *guard):
        assert identity == broker.identity(actor) and saved == thread
        assert actual_ticket == (None if action=='list' else ticket)
        if 'explicitBlank' in request:
            assert guard[0] is False and guard[1][0]() and guard[1][1]>time.monotonic()
        data = rpc(action, request)
        return ticket, POLICY, data

    def generate(control, body):
        offered = [spec['function']['name'] for spec in body.get('tools', [])]
        if check:
            check(body)
        if ai.requested_blank(prompt):
            assert len(offered)==1 and offered[0].endswith('_new-blank_0')
            assert 'tool_choice' not in body and body['parallel_tool_calls'] is False
            assert 'UNTRUSTED' not in json.dumps(body)
        native = calls if calls is not None else [structured(offered[0])]
        return dict(choices=[dict(finish_reason=finish, message=dict(content='Unverified success.', tool_calls=native))])

    broker.rpc = relay
    payload = dict(model=ai_chat.MODEL, _chat=dict(owner=actor_id,id=thread), _wordcraft=actor,
                   messages=[dict(role='user',content=prior), dict(role='assistant',content=prior),
                             dict(role='user',content=prompt)])
    if ai.requested_blank(prompt):
        payload['_blank_live'] = lambda: True
    with patch.object(ai_chat,'selection',return_value=ai_chat.MODEL), \
         patch.object(ai_chat,'route',return_value=nullcontext(('unused','mock'))), \
         patch.object(ai_chat.chat_control,'generate',side_effect=generate) as run:
        result = ai_chat.render(payload,wordcraft=wordcraft)
        assert run.call_count <= 1
        wordcraft.save.assert_not_called()
        wordcraft.revise.assert_not_called()
        return result['text']


async def open_ui(rpc, prompt, *, credentials=None, catalog=None, wire=None):
    metadata, stored = credentials or origin(prompt)
    async def caller(event):
        data = event['data']
        assert event['type']=='webos:commands'
        assert data['session_id']==metadata['session_id'] and data['origin']=='https://desktop.invalid'
        if wire:
            return wire(event)
        if data['action']=='cancel-blank':
            return None
        result = rpc(data['action'], data['request'])
        if data.get('blank') and data['action']=='list' and result:
            result = dict(result, blankRenderer=data['blank']['key'], blankWrapper=data['blank']['key'])
        return result
    with patch.dict(os.environ,WEBOS_PARENT_ORIGIN='https://desktop.invalid'):
        return await ow['open_commands'](caller, metadata['session_id'], catalog=catalog,
                                         blank=ow['blank_request'](metadata, stored))


async def render_ui(rpc, prompt, *, credentials=None, batch=None, finish='tool_calls', wire=None):
    with patch.dict(os.environ,WEBOS_PARENT_ORIGIN='https://desktop.invalid'):
        tools = await open_ui(rpc,prompt,credentials=credentials,wire=wire)
        try:
            if tools:
                name, = tools
                assert 'UNTRUSTED' not in str(tools[name]['spec'])
                batches = [[structured(name)]] if batch is None else batch
                if ow['approve_blank_batch'](tools, batches, finish):
                    await tools[name]['callable']()
        finally:
            await ow['release_blank'](tools)
    return ow['blank_message'](tools, 'm')['content'][0]['text']


class BlankEditors(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, WEBOS_BLANK_EDITORS='1'))

    def test_strict_service_opt_in(self):
        for value in ('', '0', 'true', 'yes', '01', '1 ', '2', None):
            with patch.dict(os.environ):
                if value is None:
                    os.environ.pop('WEBOS_BLANK_EDITORS',None)
                else:
                    os.environ['WEBOS_BLANK_EDITORS']=value
                for prompt in PROMPTS.values():
                    for result in (render_ai(self.fail,prompt),asyncio.run(render_ui(self.fail,prompt))):
                        self.assertIn('Office menu',result)

    def test_both_clients_must_echo_the_same_key(self):
        for wrong in ('wrapper','renderer','both','stale-key','extra'):
            events=[]
            def wire(event):
                data=event['data']
                events.append(data['action'])
                if data['action']=='list':
                    reply=snapshot('spreadsheet')
                    key=data['blank']['key']
                    if wrong not in ('wrapper','both'):
                        reply['blankWrapper']=key
                    if wrong not in ('renderer','both'):
                        reply['blankRenderer']=uid() if wrong=='stale-key' else key
                    if wrong=='extra':
                        reply['unrecognized']=True
                    return reply
            text=asyncio.run(render_ui(self.fail,PROMPTS['spreadsheet'],wire=wire))
            self.assertIn('Office menu',text)
            self.assertEqual(events,['list','cancel-blank'])

    def test_exact_direct_instructions(self):
        for parser in (ai.requested_blank,ow['requested_blank']):
            for noun in ('document','spreadsheet','workbook'):
                app = 'document-editor' if noun=='document' else 'spreadsheet'
                for verb in ('Create an empty', 'Please start a new blank', 'Could you open one blank',
                             'MAKE ME A BLANK', 'open blank'):
                    prompt = f'{verb} {noun}'
                    self.assertEqual(parser(prompt+'?'),app)
                    for fmt in ('“{}”', '"{}"', 'Do not {}', 'Example: {}', 'If you could {}', 'I might {}',
                                'Explain how to {}', '{} and save it', '{} or open another', 'Say: {}',
                                '{} from Notes', '{} with text', '{}\n', '{}; delete', '{} (sample)', '{}\x00'):
                        self.assertIsNone(parser(fmt.format(prompt)), fmt)
            for item in (None, [], '<blank>', 'please open a blank', 'create a WordCraft docx',
                         'open the last file', 'list my files', 'new spreadsheet', 'ordinary chat'):
                self.assertIsNone(parser(item))

    def test_only_original_foreground_user_message(self):
        meta,last = origin(PROMPTS['document-editor'])
        self.assertIsNotNone(ow['blank_request'](meta,last))
        for key in ('message_id','session_id','user_id','chat_id','user_message_id'):
            self.assertIsNone(ow['blank_request']({**meta,key:None},last))
        for key in ('assistant_message_id','regeneration_message_id','tool_approval_resume','internal',
                    'automation_id','files','skill_ids','tool_ids','subagent'):
            self.assertIsNone(ow['blank_request']({**meta,key:True},last))
        for changed in (dict(role='assistant'),dict(content='quote'),dict(id=uid()),dict(files=['other'])):
            self.assertIsNone(ow['blank_request'](meta,{**last,**changed}))
        queries=[]
        def ordinary(action,request):
            queries.append(request)
            return snapshot('document-editor')
        render_ai(ordinary,'What is a document?',prior=last['content'],calls=[])
        self.assertFalse(any('explicitBlank' in r for r in queries))
        self.assertFalse(asyncio.run(open_ui(ordinary,'What is a document?')))
        self.assertFalse(any('explicitBlank' in r for r in queries))

    def test_full_dispatch_and_fixed_reply(self):
        for app,prompt in PROMPTS.items():
            for transport in (render_ai, lambda f,p: render_ai(f,p,draft=True),
                              lambda f,p: asyncio.run(render_ui(f,p))):
                seen=[]
                def rpc(action,request):
                    seen.append((action,request))
                    if action=='list':
                        return snapshot(app)
                    return dict(status='opened',appId=app,windowId='7')
                self.assertIn('Nothing was saved.',transport(rpc,prompt))
                self.assertEqual([n for n,_ in seen],['list','execute'])
                query,execute = [v for _,v in seen]
                self.assertRegex(query['turn'],'^[0-9a-f]{32}$')
                self.assertEqual(set(query),{'turn','explicitBlank'})
                self.assertEqual(query['explicitBlank'],app)
                self.assertEqual(execute,{**query,'args':{},'id':execute['id'],'index':0})

    def test_consumed_after_cancellation_lost_response_and_reconnect(self):
        app='document-editor'
        prompt=PROMPTS[app]
        for result in (None,dict(error='Blank document request cancelled.'),
                       dict(status='opened',appId='spreadsheet',windowId='3'),
                       dict(status='opened',appId=app,windowId='2',path='UNTRUSTED')):
            turn=uid()
            auth=origin(prompt)
            seen=[]
            def rpc(action,request):
                seen.append(action)
                return snapshot(app) if action=='list' else result
            for attempt in range(2):
                auth[0]['session_id']=uid()
                for text in (render_ai(rpc,prompt,turn=turn),asyncio.run(render_ui(rpc,prompt,credentials=auth))):
                    self.assertNotIn('Opened a blank', text)
                    self.assertNotIn('UNTRUSTED', text)
            self.assertEqual(seen,['list','execute']*2)

    def test_no_argument_repair_recovery_or_second_attempt(self):
        app = 'spreadsheet'
        prompt=PROMPTS[app]
        def rpc(action,request):
            self.assertEqual(action,'list')
            return snapshot(app)
        for ui in (False,True):
            name='webos_spreadsheet_new_blank' if ui else 'browser_spreadsheet_new-blank_0'
            valid=structured(name)
            batches=[[],[valid,valid],[structured('browser_document-editor_new-blank_0')],
                     [dict(valid,type='text')],[structured(name,'{}{}')],[structured(name,'')],
                     [structured(name,'{"file":"private"}')],[structured(name,'{"app":"text"}')],
                     [structured(name,'{"__approval__":{"required":false}}')],[structured(name,'null')]]
            for calls,finish in [(b,'stop') for b in batches]+[([valid],'length'),([valid],'failed')]:
                text = (asyncio.run(render_ui(rpc,prompt,batch=[calls],finish=finish)) if ui else
                        render_ai(rpc,prompt,calls=calls,finish=finish))
                self.assertIn('No blank editor',text)

    def test_ambiguous_or_failed_provider_calls_never_reach_desktop(self):
        name = 'browser_spreadsheet_new-blank_0'
        call = structured(name)
        message = dict(role='assistant', tool_calls=[call])
        choice = dict(message=message, finish_reason='tool_calls')
        execute = Mock()
        actions = {name: (None, execute)}
        for bad in (dict(choice, index=False), dict(choice, error='failed'),
                    dict(choice, message=dict(message, role='user')),
                    dict(choice, message=dict(message, refusal='no')),
                    dict(choice, message=dict(message, function_call={})),
                    *(dict(choice, message=dict(message, tool_calls=[dict(call, **extra)]))
                      for extra in (dict(status='failed'), dict(id=''), dict(id=None), dict(index=1),
                                    dict(recovered_from_text=True), dict(execution_error='failed')))):
            self.assertEqual(ai.structured_blank(bad, actions), ai.NO_BLANK)
        execute.assert_not_called()

    def test_offer_cannot_be_substituted(self):
        for cls in (ai.BlankTurn,ow['BlankTurn']):
            for bad in ('command','window','schema','app','extra','consent'):
                clean=snapshot('spreadsheet')
                item=clean['commands'][0]
                if bad=='window':item['windowId']='5'
                if bad=='command':item['id']='inspect'
                if bad=='schema':item['parameters']['additionalProperties']=0
                if bad=='app':item['appId']='document-editor'
                if bad=='extra':clean['commands'].append(item)
                if bad=='consent':clean['documentConsent']=1
                self.assertIsNone(cls.reserve('spreadsheet',(uid(),)).offer(clean))

    def test_atomic_reservation_consumption_and_timeout(self):
        for cls in (ai.BlankTurn,ow['BlankTurn']):
            key=(uid(),uid())
            def race(callback):
                barrier=threading.Barrier(16)
                def claimant(index):
                    barrier.wait(5)
                    return callback()
                with concurrent.futures.ThreadPoolExecutor(16) as pool:
                    return [x for x in pool.map(claimant,range(16)) if x]
            permit,=race(lambda:cls.reserve('spreadsheet',key))
            permit.offer(snapshot('spreadsheet'))
            request,=race(lambda:permit.take({}))
            self.assertEqual(request['turn'],permit.turn)
            expired=cls.reserve('spreadsheet',(uid(),))
            expired.offer(snapshot('spreadsheet'))
            with patch.object(time,'monotonic',return_value=expired.expires):
                self.assertIsNone(expired.take({}))
            self.assertIsNone(expired.take({}))

if __name__=='__main__':
    unittest.main()
