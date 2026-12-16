"""Offline integration against an ephemeral clone of the local WebOS QA cluster."""
import asyncio
import hashlib
import json
import os
import secrets
import sys
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace as NS

import psycopg
from psycopg import sql
from multidict import CIMultiDict
from aiohttp import web

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from webos_inference import InferenceAPI, chatlink, cache, fleet_jobs, metering
from webos_inference.store import Store, InferenceError

ROOT = Path(__file__).resolve().parent
SOCKET = Path(os.environ['LAB']).resolve()/'socket'
MODEL='qwen4-llm-49-gpu'
SLOT='offline-test'
SECRET=secrets.token_bytes(32)
SERVICE='isolated'
DB='webos_qa_admission_'+secrets.token_hex(10)
RUN=secrets.token_hex(10)
BODY=dict(model=MODEL,messages=[dict(role='user',content='offline synthetic')],max_tokens=8)
RESULT=dict(model=MODEL,choices=[dict(message=dict(role='assistant',content='mock'),finish_reason='stop')],
            usage=dict(prompt_tokens=3,completion_tokens=1))


@contextmanager
def database():
    if not __debug__ or os.getenv('PGHOST')!=str(SOCKET) or os.getenv('PGPORT')!='55433':
        raise RuntimeError('Local socket required')
    for name in list(os.environ):
        if name.startswith('PG'):
            del os.environ[name]
    service=ROOT/(DB+'.conf')
    os.umask(0o077)
    with psycopg.connect(host=str(SOCKET),port=55433,dbname='postgres',autocommit=True) as admin:
        assert admin.execute('SELECT inet_server_addr() IS NULL').fetchone()==(True,)
        admin.execute(sql.SQL('CREATE DATABASE {} TEMPLATE webos_qa_compute_queue01').format(sql.Identifier(DB)))
        try:
            service.write_text(f'[{SERVICE}]\nhost={SOCKET}\nport=55433\ndbname={DB}\n')
            os.environ['PGSERVICEFILE']=str(service)
            with Store(SERVICE).transaction() as db:
                assert db.execute('SELECT current_database() AS name').fetchone()['name']==DB
            yield
        finally:
            service.unlink(missing_ok=True)
            admin.execute(sql.SQL('DROP DATABASE {} WITH (FORCE)').format(sql.Identifier(DB)))
            assert not admin.execute('SELECT 1 FROM pg_database WHERE datname=%s',(DB,)).fetchone()
            print('Disposable database removed', flush=True)


class GateStore(Store):
    def __init__(self,phase=None):
        super().__init__(SERVICE)
        self.phase=phase
        self.arrived=threading.Event()
        self.go=threading.Event()
        self.local=threading.local()
        self.calls=[]

    def admit(self,*args,**kwargs):
        self.local.admitting=True
        try:
            return super().admit(*args,**kwargs)
        finally:
            self.local.admitting=False

    @contextmanager
    def transaction(self):
        def gate(where):
            if getattr(self.local,'admitting',False) and where==self.phase:
                self.arrived.set()
                assert self.go.wait(5),'gate watchdog'
        with super().transaction() as db:
            yield db
            gate('before')
        gate('after')

    def finish(self,row,status):
        self.calls.append(status)
        super().finish(row,status)


class Content:
    async def iter_chunked(self,size):
        yield json.dumps(BODY).encode()


class Local(InferenceAPI):
    def __init__(self,store,key,meter,job):
        self.store=store
        self.identity=key
        self.worker_groups={MODEL:dict(deployments=[SLOT])}
        self.metered_models={MODEL}
        self.meter=meter
        self.pending=set()
        self.fleet_tasks={}
        self.tip_locks={}
        self.tip_waiters={}
        self.fleet_enabled=False
        self.dispatches=0
        self.request=NS(headers=CIMultiDict({'Idempotency-Key':str(job)}),remote=None,
                        content=Content(),transport=NS(is_closing=lambda:False),
                        content_type='application/json',content_length=None)

    async def key(self,request):
        return self.identity

    async def upstream(self,*args,**kwargs):
        self.dispatches+=1
        raise AssertionError('unexpected dispatch')


def query(store,statement,*args):
    with store.transaction() as db:
        return db.execute(statement,args).fetchall()


def state(store,key,retry):
    return query(store,"""SELECT r.id, r.status, r.cc, o.settled_at IS NOT NULL AS settled,
           o.execution IS NOT NULL AS authorized,o.receipt_hash IS NOT NULL AS signed
           FROM request r JOIN meter_order o ON o.request_id=r.id
           WHERE r.key_id=%s AND r.retry_key=%s""",key['id'],retry)


def operations(store,job):
    return query(store,"""SELECT status,amount FROM webos_ledger.operations
              WHERE reference IN ('inference-hold:'||%s,'gpu:'||%s) ORDER BY seq""",str(job),str(job))


def event(store,meter,job,op='authorize',bad=False,**extra):
    data=dict(slot=SLOT,request=str(job),execution=str(job))
    if op=='authorize':
        data.update(inputs=8,outputs=8)
    else:
        data.update(counters=dict(resident=0,host_ram=0,local_disk=0,evaluated=3,accepted=1,unknown=0),
                    single_leg=True,native_instance='fixture',native_request='mock',outcome='stop')
    data.update(extra)
    return meter.event(store,op,data,metering.sign(b'invalid' if bad else SECRET,op,data))


async def handoff(kind,phase,key,meter):
    store=GateStore(phase)
    job,parent=uuid.uuid4(),uuid.uuid4()
    api=Local(store,key,meter,job)
    retry=str(job)
    if kind=='chat':
        retry='lc-'+str(job)
        call=chatlink.execute(api,key,str(job),dict(body=BODY,conversation=str(parent)))
    else:
        if kind=='fleet':
            api.fleet_enabled=True
            api.request.headers.update({'X-WebOS-QCodex-Thread':str(job),
                'X-WebOS-QCodex-Fork-Parent':str(parent),'X-WebOS-QCodex-Turn':str(uuid.uuid4())})
            fleet_jobs.register(store,key,job,parent,uuid.uuid4(),'gpu',MODEL,dict(mock=True),time.time()+90)
            retry='fleet-'+str(job)
        call=api.chat(api.request)
    task=asyncio.create_task(call)
    try:
        assert await asyncio.to_thread(store.arrived.wait,3),'admission never reached'
        visible=state(store,key,retry)
        assert len(visible)==int(phase=='after')
        if kind=='fleet':
            command=dict(action='cancel-job',thread=str(parent),job=str(job))
            cancel=asyncio.create_task(fleet_jobs.command(api,key,command))
            async with asyncio.timeout(2):
                while not any(t.cancelling() for t in api.fleet_tasks.values()):
                    await asyncio.sleep(.002)
        else:
            for _ in range(3):
                task.cancel()
                await asyncio.sleep(0)
                assert not task.done()
    finally:
        store.go.set()
    if kind=='fleet':
        assert (await cancel)['status']=='cancelled'
        assert (await task).status==409
        assert (await fleet_jobs.command(api,key,command))['status']=='cancelled'
        assert fleet_jobs.select(store,key,job)['snapshot'] is None
    else:
        try:
            await task
        except asyncio.CancelledError:
            pass
        else:
            raise AssertionError('missed cancellation')
    assert not api.pending and not api.fleet_tasks
    assert store.calls==['cancelled'] and api.dispatches==0
    row,=state(store,key,retry)
    assert row['status']=='cancelled' and row['settled'] and not row['authorized'] and not row['cc']
    assert operations(store,row['id'])==[]


def setup(store):
    keys=query(store,"""SELECT DISTINCT ON (k.owner) k.id,k.owner,k.label FROM api_key k
        JOIN webos_identity.account a ON a.subject=k.owner WHERE k.revoked_at IS NULL AND NOT a.disabled
        ORDER BY k.owner,k.id LIMIT 2""")
    assert len(keys)==2
    with store.transaction() as db:
        # This isolated template predates fleet registration. Supply its row shape
        # solely for the conditional request binding and snapshot release probe.
        db.execute("""CREATE TABLE IF NOT EXISTS fleet_job (
            owner text,key_id uuid, job uuid PRIMARY KEY,parent uuid,anchor uuid,target text,kind text,
            snapshot jsonb,expires timestamptz,created_at timestamptz DEFAULT now(),
            cancelled boolean DEFAULT false,request_id uuid REFERENCES request(id))""")
    return keys

async def duplicate_and_cache(store,keys,meter):
    # The two local synthetic users deliberately reuse a turn and thread UUID.
    # Account and key ownership must still separate receipts, cache and replies.
    thread,turn=uuid.uuid4(),uuid.uuid4()
    data=dict(body=BODY,conversation=str(turn))
    scopes=[]
    for i,key in enumerate(keys):
        marker='isolated-'+str(i)
        api=Local(store,key,meter,thread)
        ready,go=asyncio.Event(),asyncio.Event()
        retry='lc-'+str(thread)

        class Reply:
            status=200
            headers={'x-litellm-model-id':SLOT}
            async def __aenter__(self):
                return self
            async def __aexit__(self,*args):
                pass
            async def json(self):
                return dict(RESULT,choices=[dict(message=dict(role='assistant',content=marker),finish_reason='stop')])

        async def simulated_worker(payload):
            api.dispatches+=1
            row,=state(store,key,retry)
            job=row['id']
            assert not operations(store,job)
            assert payload['prompt_cache_key']==meter.binding(job,8,'')
            try:
                event(store,meter,job,bad=True)
            except InferenceError as exc:
                assert exc.status==401
            else:
                raise AssertionError('accepted invalid signature')
            assert not operations(store,job)
            grants = await asyncio.gather(*(asyncio.to_thread(event,store,meter,job) for _ in range(3)))
            assert all(g==grants[0] and g['granted'] for g in grants)
            scopes.append(grants[0]['cache_scope'])
            assert scopes[-1]==meter.cache_scope(key['owner'],thread,SLOT)
            assert len(set(scopes))==len(scopes)
            held,=operations(store,job)
            assert held['status']=='held' and held['amount']==grants[0]['ceiling_cc']
            available,busy=cache.inventory(store,key['owner'],thread,meter.tariff)
            assert busy and len(available)==1 and available[0]['worker_slot']==SLOT
            if i==0:
                assert cache.inventory(store,keys[1]['owner'],thread,meter.tariff)==([],False)
                assert chatlink.receipt(store,keys[1]['owner'],keys[1]['id'],job=thread)==[]
            assert cache.inventory(store,key['owner'],uuid.uuid4(),meter.tariff)==([],False)
            ready.set()
            await go.wait()
            replies=await asyncio.gather(*(asyncio.to_thread(event,store,meter,job,'receipt') for _ in range(3)))
            assert replies==[{'acknowledged':True}]*3
            return Reply(),MODEL

        api.upstream=simulated_worker
        def send():
            return chatlink.execute(api,key,str(thread),data)
        active=asyncio.create_task(send())
        waiting=asyncio.create_task(ready.wait())
        try:
            await asyncio.wait((active,waiting),return_when=asyncio.FIRST_COMPLETED)
            if active.done():
                await active
                raise AssertionError('early result')
            try:
                await send()
            except web.HTTPConflict:
                pass
            else:
                raise AssertionError('inflight duplicate dispatched')
        finally:
            go.set()
            waiting.cancel()
        answer=await active
        assert answer['choices'][0]['message']['content']==marker
        assert await send()==answer and api.dispatches==1
        row,=state(store,key,retry)
        job=row['id']
        assert row['status']=='completed' and row['settled'] and row['signed'] and row['cc']>0
        assert event(store,meter,job,'receipt')=={'acknowledged':True}
        await asyncio.gather(*(asyncio.to_thread(store.finish,row,t) for t in ['failed','cancelled','completed']))
        assert state(store,key,retry)==[row]
        hold,charge=operations(store,job)
        assert hold['status']=='released' and charge==dict(status='posted',amount=row['cc'])
        assert not cache.inventory(store,key['owner'],thread,meter.tariff)[1]
        receipt,=chatlink.receipt(store,key['owner'],key['id'],job=thread)
        assert receipt['cc']==row['cc'] and not receipt['pending']
    print('PASS two-owner cache and replay isolation, signed receipts, concurrent grants and finalization')


def recovery(store,key,meter):
    for stage in ('unclaimed','granted','generated','worker-failed','cancelled'):
        thread,turn=uuid.uuid4(),uuid.uuid4()
        retry=RUN+'-'+stage
        row=store.admit(key,MODEL,BODY['messages'],17,retry,hashlib.sha256(retry.encode()).digest(),
                        meter_order=(meter.tariff,[MODEL],8,thread,turn,None))
        job=row['id']
        if stage!='unclaimed':
            assert event(store,meter,job)['granted']
        if stage=='generated':
            store.save_reply(row,RESULT,2,(3,1))
            assert event(store,meter,job,'receipt')==dict(acknowledged=True)
        if stage in ('worker-failed','cancelled'):
            terminal='failed' if stage=='worker-failed' else 'cancelled'
            store.finish(row,terminal)
            assert operations(store,job)[0]['status']=='held'
            assert not state(store,key,retry)[0]['settled']
            assert event(store,meter,job,'receipt',outcome=terminal)==dict(acknowledged=True)
        else:
            restarted=Store(SERVICE)
            assert restarted.recover(startup=True)==1
            assert restarted.recover(startup=True)==0
            if stage=='granted':
                assert not state(store,key,retry)[0]['settled']
                assert event(store,meter,job,'receipt',outcome='interrupted',execution_retired=True,
                             final_counts=False,counters={k:0 for k in (*metering.COUNTERS,'unknown')})==dict(acknowledged=True)
        terminal,=state(store,key,retry)
        assert terminal['settled']
        assert terminal['status']=={'generated':'completed','worker-failed':'failed',
                                    'cancelled':'cancelled'}.get(stage,'interrupted')
        ops=operations(store,job)
        if stage=='unclaimed':
            assert not ops
            try:
                event(store,meter,job)
            except InferenceError:
                pass
            else:
                raise AssertionError('late authorization accepted')
        elif stage in ('generated','cancelled'):
            assert [o['status'] for o in ops]==['released','posted'] and ops[-1]['amount']==terminal['cc']>0
        else:
            assert [o['status'] for o in ops]==['released'] and terminal['cc']==0
    print('PASS startup recovery, delayed retirement, failure and cancellation after grant')


async def run():
    store=Store(SERVICE)
    before=query(store,"SELECT seq FROM webos_ledger.operations WHERE status='held' ORDER BY seq")
    keys=setup(store)
    meter=metering.Metering(store.active_tariff(),secrets.token_bytes(32),{SLOT:(MODEL,SECRET)})
    meter.cache_slots={SLOT}
    for kind in ('chat','public','fleet'):
        for phase in ('before','after'):
            await asyncio.wait_for(handoff(kind,phase,keys[0],meter),10)
            print('PASS',kind,phase,'commit',flush=True)

    await asyncio.wait_for(duplicate_and_cache(store,keys,meter),15)
    recovery(store,keys[0],meter)
    assert query(store,"SELECT seq FROM webos_ledger.operations WHERE status='held' ORDER BY seq")==before
    assert query(store,'SELECT 1 FROM meter_order WHERE settled_at IS NULL')==[]
    assert query(store,"SELECT 1 FROM request WHERE status IN ('running','generated')")==[]
    print('PASS no residual running requests, pending meter orders, or new held operations')

if __name__=='__main__':
    with database():
        asyncio.run(run())
