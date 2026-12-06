"""Regress the real gateway's quoted JMAP envelope and replay protocol."""
import copy
from base64 import b64encode
import hmac
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from uuid import uuid4

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from mail_billing import MailBilling, RELAY_HEADER, observation_key
from mail_recovery import RetryTrace, TraceReplay
from mail_relay_events import PATH as RELAY_EVENTS_PATH, attach_relay_events
from mail_transport import transport_app
from sso_gateway import Denied, MailGateway

ORIGIN = 'https://ksu.codes'
PREFIX = '/api/mailcraft/jmap'
ACTOR = 'user:00000000-0000-0000-0000-000000000001'
OTHER = 'user:00000000-0000-0000-0000-000000000002'


def message(*recipients):
    return {'using': ['urn:ietf:params:jmap:core','urn:ietf:params:jmap:submission'],
        'methodCalls':[
            ['Email/import',{'accountId':'A1','emails':{'original':{'blobId':'B1'}}},'import'],
            ['EmailSubmission/set',{'accountId':'A1','create':{'send':{
                'identityId':'I1','emailId':'#original','envelope':{
                    'mailFrom':{'email':'sender@ksu.codes','parameters':None},
                    'rcptTo':[{'email':x,'parameters':None} for x in recipients]
                }
            }}},'submit']
        ]}


class MeteredBackend(MailBilling):
    """Represent the database contract while this suite exercises the HTTP boundary."""
    def __init__(self):
        self.control = SimpleNamespace(delivery_directory=lambda _actor: ({
            'one@ksu.codes':('mail-one','one@ksu.codes','delivery-one@ksu.codes'),
            'alias@ksu.codes':('mail-one','one@ksu.codes','delivery-one@ksu.codes'),
            'two@ksu.codes':('mail-two','two@ksu.codes','delivery-two@ksu.codes'),
        }, {'pair@ksu.codes':('one@ksu.codes','two@ksu.codes')},True,True))
        self.secret = bytes(range(32))
        self.requests = {}
        self.jobs = {}
        self.debits = []

    def _read(self, statement, parameters, *, worker=False):
        if 'outbound_payers' in statement:
            return []
        if 'outbound_funding' in statement:
            actor, _sid, _business, price = parameters
            return {'payer':actor,'payerName':'Sender','trial':str(price),'regular':'0','available':True}
        if 'outbound_statement' in statement:
            actor, _sid, reference = parameters
            return copy.deepcopy(self.requests.get((actor,str(reference))))
        if 'outbound_source' in statement:
            return 'A'*32
        if 'reserve_outbound' in statement:
            actor, _sid, reference, _digest, _business, routes, price, _funding, _source = parameters
            if (actor,reference) in self.requests:
                return copy.deepcopy(self.requests[(actor,reference)])
            identifier = str(uuid4())
            values = {'id':identifier,'reference':reference,'submissionResponse':None,'dispatchStarted':False,
                      'held':str(price),'charged':'0','released':'0',
                      'deliveries':copy.deepcopy(routes.obj)}
            for line in values['deliveries']:
                line['outcome'] = None
                line['status'] = 'held'
            self.requests[(actor,reference)] = values
            self.jobs[identifier] = values
            return copy.deepcopy(values)
        job = self.jobs[parameters[0]]
        assert worker
        if 'claim_dispatch' in statement:
            if job['dispatchStarted']:
                return False
            job['dispatchStarted'] = True
            return True
        if 'record_submission' in statement:
            _batch, submission, response = parameters
            job['submission'] = submission
            job['submissionResponse'] = response.obj
            return copy.deepcopy(job)
        if 'finish_delivery' in statement:
            _batch, target, outcome, _observation = parameters
            recipient = next(x for x in job['deliveries'] if x['key']==target)
            if recipient['outcome'] is None:
                recipient['outcome'] = outcome
                price = 100 if recipient['unit']=='relay' else 1
                job['held'] = str(int(job['held'])-price)
                if outcome == 'rejected-before-relay':
                    job['released'] = str(int(job['released'])+price)
                    recipient['status'] = 'released'
                else:
                    self.debits.append((job['id'],target,price))
                    job['charged'] = str(int(job['charged'])+price)
                    recipient['status'] = 'posted'
            return copy.deepcopy(job)
        raise AssertionError(statement)


class BilledMailTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        binding = Path(tmp.name)/'bindings.json'
        binding.write_text(json.dumps({
            ACTOR:{'address':'sender@ksu.codes','password':'fixture-sender'},
            OTHER:{'address':'other@ksu.codes','password':'fixture-other'},
        }))
        self.billing = MeteredBackend()
        self.sent = []
        self.reject_submission = False

        async def jmap(request):
            self.sent.append(await request.json())
            result = {'notCreated':{'send':{'type':'invalidRecipients'}}} if self.reject_submission else {
                'created':{'send':{'id':'accepted-one'}}
            }
            return web.json_response({'methodResponses':[['Email/import',{'created':{'original':{'id':'draft'}}},'import'],
                ['EmailSubmission/set',result,'submit']]})
        app = web.Application()
        app.router.add_post('/jmap/',jmap)
        testmail = TestServer(app)
        await testmail.start_server()
        self.addAsyncCleanup(testmail.close)
        self.gateway = MailGateway(ORIGIN,binding,lambda *_:True,
            str(testmail.make_url('/')).rstrip('/'),billing=self.billing)
        app = web.Application()
        self.gateway.register(app)
        self.client = TestClient(TestServer(app))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    def headers(self, actor=ACTOR):
        principal = SimpleNamespace(sub=actor,sid='fixture',deadline=10**10,kind='registered')
        key = self.gateway.issue(principal,{'resource':'mailcraft','operation':'ticket'})['ticket']
        return {'Host':'ksu.codes','Origin':ORIGIN,'Authorization':'Bearer '+key}

    async def quote(self, header, data):
        async with self.client.post(PREFIX+'/delivery-quote',headers=header,json={'request':data,'business':None}) as response:
            self.assertEqual(response.status,200,await response.text())
            return await response.json()

    async def test_receiving_has_no_billing_settings_or_sponsor_payer(self):
        principal = SimpleNamespace(sub=ACTOR,sid='fixture',deadline=10**10,kind='registered')
        for request in ({'operation':'inbound-settings'},
                        {'operation':'inbound-budget','cap':1,'sponsorship':str(uuid4())}):
            with self.assertRaises(Denied):
                self.gateway.issue(principal, {'resource':'mailcraft',**request})
        self.assertEqual(self.billing.jobs,{})

    async def test_mixed_alias_group_quote_actual_submission_and_replay(self):
        headers = self.headers()
        draft = message('alias@ksu.codes','outside@relay.example','pair@ksu.codes','one@ksu.codes',
                        'Outside@relay.example')
        async with self.client.post(PREFIX+'/',headers=headers,json=draft) as unreviewed:
            self.assertEqual(unreviewed.status,409)
        self.assertEqual(self.sent,[])
        review = await self.quote(headers,draft)
        self.assertEqual((review['local'],review['external'],review['total']),(2,1,102))
        send = dict(headers,**{'X-WebOS-Mail-Confirmation':review['confirmation']})
        async with self.client.post(PREFIX+'/',headers=send,json=message('one@ksu.codes')) as edited:
            self.assertEqual(edited.status,409)
        async with self.client.post(PREFIX+'/',headers=send,json=draft) as submitted:
            self.assertEqual(submitted.status,200)
            actual = await submitted.json()
        rewritten = self.sent[0]['methodCalls'][-1][1]['create']['send']['envelope']['rcptTo']
        self.assertEqual({item['email'] for item in rewritten},{'one@ksu.codes','two@ksu.codes','outside@relay.example'})
        self.assertEqual(len(rewritten),3)
        batch = next(iter(self.billing.jobs.values()))
        for delivery in batch['deliveries']:
            self.billing.record_destination(batch['id'],delivery['key'],
                'relay-rejected' if delivery['unit']=='relay' else 'local-delivery','fixture-delivery')
        async with self.client.post(PREFIX+'/',headers=send,json=draft) as duplicate:
            self.assertEqual(await duplicate.json(),actual)
        self.assertEqual(len(self.sent),1)
        self.assertEqual(sorted(debit[2] for debit in self.billing.debits),[1,1,100])
        async with self.client.get(PREFIX+'/delivery/'+review['reference'],headers=headers) as response:
            receipt = await response.json()
            self.assertEqual((receipt['held'],receipt['charged'],receipt['released']),('0','102','0'))
            self.assertNotIn('submissionResponse', receipt)
            self.assertNotIn('outside@relay.example', json.dumps(receipt))
        async with self.client.get(PREFIX+'/delivery/'+review['reference'],headers=self.headers(OTHER)) as denied:
            self.assertEqual(denied.status,404)

    async def test_jmap_pre_submission_rejection_releases_confirmation(self):
        self.reject_submission = True
        headers = self.headers()
        draft = message('outside@relay.example')
        review = await self.quote(headers,draft)
        send = dict(headers,**{'X-WebOS-Mail-Confirmation':review['confirmation']})
        for _ in range(2):
            async with self.client.post(PREFIX+'/',headers=send,json=draft) as response:
                self.assertEqual(response.status,200)
        async with self.client.get(PREFIX+'/delivery/'+review['reference'],headers=headers) as response:
            receipt = await response.json()
            self.assertEqual((receipt['held'],receipt['charged'],receipt['released']),('0','0','100'))
        self.assertEqual(self.billing.debits,[])
        self.assertEqual(len(self.sent),1)


class DeliveryObserverTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.queues = []
        self.events = []
        self.hook_token = 'queue-token-for-local-testing-only'
        self.signature_key = b'independent-test-webhook-signing-key'
        billing = SimpleNamespace(bind_queue=lambda *item:self.queues.append(item),
                                  observe_queue=lambda *item:self.events.append(item))
        app = transport_app(billing,self.hook_token,self.signature_key,'relay.example.net')
        self.client = TestClient(TestServer(app))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    async def test_data_hook_authenticates_and_converts_queue_identity(self):
        data = {'context':{'stage':'data','server':{'port':0},'sasl':{'login':'sender@ksu.codes'},
                           'protocol':{'version':1},'queue':{'id':'4c7567223c00000'}},
                'message':{'headers':[['Message-ID',' <draft@ksu.codes>\r\n']]},
                'envelope':{'to':[{'address':'recipient@relay.example.net'}]}}
        async with self.client.post('/queue',json=data) as response:
            self.assertEqual(response.status,403)
        authorization = {'Authorization':'Bearer '+self.hook_token}
        async with self.client.post('/queue',json=data,headers=authorization) as response:
            self.assertEqual(await response.json(),{'action':'accept'})
        self.assertEqual(self.queues,[('344338944743178240','sender@ksu.codes','draft@ksu.codes',
                                      ['recipient@relay.example.net'])])

    async def test_only_signed_recipient_rejection_from_paid_relay_settles(self):
        queue = 344338944743178240
        recipient = 'recipient@relay.example.net'
        events = [{'id':str(identity),'type':kind,'data':{'queueId':queue,'to':recipient,'hostname':host,'code':550}}
                  for identity,kind,host in [
                      (1,'delivery.rcpt-to-rejected','other.example.net'),
                      (2,'delivery.rcpt-to-failed','relay.example.net'),
                      (3,'delivery.rcpt-to-rejected','relay.example.net'),
                  ]]
        raw = json.dumps({'events':events}).encode()
        signature = b64encode(hmac.digest(self.signature_key,raw,'sha256')).decode()
        async with self.client.post('/events',data=raw+b' ',headers={'X-Signature':signature}) as response:
            self.assertEqual(response.status,403)
        async with self.client.post('/events',data=raw,headers={'X-Signature':signature}) as response:
            self.assertEqual(response.status,204)
        self.assertEqual(self.events,[(str(queue),recipient,'relay-rejected','stalwart:3')])

    async def test_incoming_messages_have_no_billing_hook(self):
        async with self.client.post('/inbound', json={}) as response:
            self.assertEqual(response.status, 404)
        self.assertEqual(self.events, [])


class RelayEventTests(IsolatedAsyncioTestCase):
    async def test_provider_identity_and_original_recipient_are_verified(self):
        billing = MailBilling.__new__(MailBilling)
        billing.secret = bytes(range(32))
        calls = []
        billing._read = lambda statement, args, *, worker: calls.append((statement, args, worker))
        batch = uuid4()
        tag = billing.relay_tag(batch)
        token = 'fixture-provider-password-used-only-here'
        recipient = 'one@relay.example.net'
        headers = {'Authorization':'Bearer '+token}
        notification = {'event':'bounce', 'id':42, 'email_id':'fixture-mail', 'auth':'fixture-username',
                        'rcpt':recipient, RELAY_HEADER.lower():tag}
        app = web.Application()
        attach_relay_events(app,billing,{'token':token,'smtpUsername':'fixture-username'})
        async with TestClient(TestServer(app)) as client:
            for event, credentials, status in [
                (notification, {}, 403),
                (notification|{'auth':'different-username'}, headers, 403),
                (notification|{RELAY_HEADER.lower():tag[:-1]+('0' if tag[-1]!='0' else '1')}, headers, 403),
                (notification|{RELAY_HEADER:tag}, headers, 403),
                (notification|{'rcpt':None}, headers, 422),
                (notification|{'event':'processed'}, headers, 204),
            ]:
                async with client.post(RELAY_EVENTS_PATH,json=event,headers=credentials) as response:
                    self.assertEqual(response.status,status)
            self.assertEqual(calls,[])
            for event, identifier in [('bounce',42),('bounce',42),('delivered',43)]:
                async with client.post(RELAY_EVENTS_PATH,json=notification|{'event':event,'id':identifier},
                                       headers=headers) as response:
                    self.assertEqual(response.status,204)
        self.assertEqual(calls[0],calls[1])
        self.assertEqual(len(calls),3)
        for (statement, args, worker), outcome in zip(calls, ['bounce','bounce','recipient-server-accepted']):
            self.assertIn('record_provider_result',statement)
            self.assertEqual(args[:3],(batch,observation_key(billing.secret,recipient),outcome))
            self.assertRegex(args[3],r'^smtp2go:[0-9a-f]{64}$')
            self.assertTrue(worker)

    async def test_authenticated_queue_tags_outside_messages_only(self):
        batch = uuid4()
        billing = MailBilling.__new__(MailBilling)
        billing.secret = bytes(range(32))
        queues = []

        def bind_queue(*entry):
            queues.append(entry)
            return batch

        billing.bind_queue = bind_queue
        token = 'fixture-private-hook-token-for-tests'
        headers = {'Authorization':'Bearer '+token}
        hook = transport_app(billing,token,b'fixture-private-signing-key-only','relay.example.net',provider_events=True)
        message = {'context':{'stage':'data','server':{'port':0},'sasl':{'login':'sender@ksu.codes'},
                              'protocol':{'version':1},'queue':{'id':'1234'}},
                   'message':{'headers':[['Message-ID','<draft@ksu.codes>']]},
                   'envelope':{'to':[{'address':'one@ksu.codes'}]}}
        async with TestClient(TestServer(hook)) as client:
            async with client.post('/queue',json=message,headers=headers) as response:
                self.assertEqual(await response.json(),{'action':'accept'})
            message['envelope']['to'].append({'address':'one@relay.example.net'})
            async with client.post('/queue',json=message,headers=headers) as response:
                self.assertEqual(await response.json(),{'action':'accept', 'modifications':[
                    {'type':'addHeader','name':RELAY_HEADER,'value':billing.relay_tag(batch)}]})
            message['message']['headers'].append([RELAY_HEADER.lower(),billing.relay_tag(batch)])
            async with client.post('/queue',json=message,headers=headers) as response:
                result = await response.json()
                self.assertEqual((result['action'],result['response']['status']),('reject',550))
        self.assertEqual(len(queues),2)


class DeliveryTraceTests(TestCase):
    def test_retry_release_requires_each_resolved_address_and_a_closed_attempt(self):
        queue = 4421
        destination = 'receiver@outside.example'
        domain = 'outside.example'
        relay = 'relay.example.net'
        ips = ['192.0.2.10','2001:db8::10']
        info = {'queueId':queue,'queueName':'remote'}
        for complete,interrupted in ((True,False),(False,False),(True,True)):
            with self.subTest(complete=complete,interrupted=interrupted):
                retry = RetryTrace(relay)
                retry.observe('queue.authenticated-message-queued',info|{'to':[destination]})
                retry.observe('delivery.attempt-start',info|{'to':[destination]})
                retry.observe('delivery.domain-delivery-start',info|{'domain':domain})
                retry.observe('delivery.ip-lookup',info|{'domain':domain,'hostname':relay,'ip':ips})
                retry.observe('delivery.connect-error',info|{'domain':domain,'hostname':relay,'remoteIp':ips[0]})
                if complete:
                    retry.observe('delivery.connect-error',info|{'domain':domain,'hostname':relay,'remoteIp':ips[1]})
                retry.observe('delivery.attempt-end',info)
                if interrupted:
                    retry.observe('telemetry.log-error',{})
                retry.observe('delivery.attempt-start',info|{'to':[destination]})
                retry.observe('delivery.failed',info|{'to':destination})
                retry.observe('delivery.dsn-perm-fail',info|{'to':destination,'total':1,'hostname':relay,
                              'details':'Connection failed: I/O error: Connection refused'})
                self.assertEqual(retry.observe('delivery.attempt-end',info),
                                 [(str(queue),destination)] if complete and not interrupted else [])

    def test_replays_complete_trusted_records_and_skips_forged_reply_details(self):
        trace = ('2026-12-05T12:46:00Z INFO SMTP RCPT TO rejected (delivery.rcpt-to-rejected) '
                 'queueId = 4421, queueName = "remote", from = "sender@ksu.codes", size = 203, '
                 'hostname = "relay.example.net", to = "receiver@outside.example", '
                 'code = 550, details = "Quoted reply, hostname = \\"fake.example\\"", elapsed = 0ms\n')
        alternative = trace.replace('hostname = "relay.example.net"','hostname = "fake.example"').replace(
            '\\"fake.example\\"','\\"relay.example.net\\"')
        with TemporaryDirectory() as directory:
            archive = Path(directory)/'webos-ledger.2026-12-05'
            archive.write_text(alternative+trace[:-1])
            archive.chmod(0o600)
            events = []
            billing = SimpleNamespace(observe_queue=lambda *item:events.append(item))
            worker = TraceReplay(Path(directory),os.getuid(),billing,'relay.example.net')
            worker.replay()
            self.assertEqual(events,[])
            with archive.open('a') as file:
                file.write('\n')
            worker.replay()
            worker.replay()
            self.assertEqual(len(events),1)
            self.assertEqual(events[0][:3],('4421','receiver@outside.example','relay-rejected'))
            archive.chmod(0o622)
            with self.assertRaises(OSError):
                worker.replay()
