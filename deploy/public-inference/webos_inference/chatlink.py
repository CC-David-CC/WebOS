"""Private LibreChat dispatch via the public inference ledger and signed worker meter."""
import asyncio
import base64
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import sqlite3
import time
import uuid
from aiohttp import web, ClientTimeout
from . import drain, admission, cache, continuations, metering, catalog, placement, usage
from .store import InferenceError

SOCKET = Path(os.environ.get('RUNTIME_DIRECTORY','/run/webos-chat-dispatch')) / 'dispatch.sock'
LOG = logging.getLogger('webos.chat')
TASKS = {}

def identity(store, secret, owner):
    digest = hmac.digest(secret, b'librechat/' + owner.encode(), 'sha256')
    key_id = uuid.UUID(bytes=digest[:16], version=4)
    suffix = base64.urlsafe_b64encode(hmac.digest(secret, digest, 'sha256')).decode().rstrip('=')
    token = f'ccapi_{key_id.hex}_{suffix}'
    with store.transaction() as db:
        store.lock_account(db, owner)
        db.execute("""INSERT INTO api_key(id,owner,label,verifier)
                   VALUES(%s,%s,'LibreChat',%s) ON CONFLICT(id) DO NOTHING""",
                   (key_id,owner,hashlib.sha256(token.encode()).digest()))
    key = store.authenticate(token)
    if key['owner'] != owner:
        raise web.HTTPForbidden()
    return key

def receipt(store, owner, key_id, job=None, conversation=None):
    with store.transaction() as db:
        return db.execute("""
            SELECT r.codex_thread::text AS job, r.status, r.cc, r.model AS grp,
                o.worker_slot AS slot, o.tariff, o.settled_at IS NULL AS pending,
                m.resident, m.host_ram, m.local_disk, m.evaluated, m.accepted
            FROM request r JOIN meter_order o ON r.id=o.request_id
            LEFT JOIN meter m ON r.id=m.request_id
            WHERE r.owner=%s AND r.key_id=%s AND
            """+('r.codex_thread=%s' if job else 'r.codex_turn=%s')+
            ' ORDER BY r.started_at DESC LIMIT 100', (owner,key_id,job or conversation)).fetchall()

def lookup(store, key, job):
    rows = receipt(store,key['owner'],key['id'],job=job)
    if rows:
        return rows[0]
    # Preserve existing branches from the earlier flat-rate release.
    path=Path(os.environ.get('STATE_DIRECTORY','/var/lib/webos-chat-dispatch'))/'usage.db'
    if path.is_file():
        from contextlib import closing
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
            db.row_factory=sqlite3.Row
            return db.execute("""SELECT slot,grp,'completed' AS status FROM orders
                WHERE owner=? AND job=? AND outcome='ok'""",(key['owner'],job)).fetchone()

async def checkpoint(api, key, job):
    row=await asyncio.to_thread(lookup,api.store,key,job)
    if not row or row['status']!='completed' or row['slot'] not in api.cache_ports:
        raise web.HTTPConflict(text='No saved GPU turn')
    status=await cache.contact(api,key['owner'],job,row['slot'])
    copy=(status or {}).get('automatic')
    if not copy or not 4<=copy['tokens']<321024:
        raise web.HTTPConflict(text='GPU checkpoint no longer available')
    return row,copy

async def dispatch_cpu(api, group, payload):
    # Only tier_busy is guaranteed to occur before admission. Never submit
    # again after a reader received the job, including on a network error.
    deadline = time.monotonic() + 5400
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise web.HTTPGatewayTimeout(text='Timed out waiting for a CPU')
        try:
            return await continuations.dispatch(
                api, group, payload, {'timeout': ClientTimeout(total=remaining, connect=5)})
        except InferenceError as error:
            if error.status != 429 or error.code != 'tier_busy':
                raise
            await asyncio.sleep(min(1, remaining))


async def execute(api,key,job,data):
    model=data['body']['model']
    group=api.worker_groups[model]
    cpu='cpu_ports' in group
    payload=dict(data['body'],stream=False)
    limit=min(128 if cpu else 32768,payload.get('max_tokens',2048))
    payload['max_tokens']=limit
    inner=''
    if cpu:
        payload=dict(model=model,messages=payload['messages'],max_tokens=limit,stream=False)
        if data.get('parent'):
            root,saved=await checkpoint(api,key,data['parent'])
            if root['grp'][:-3]+'cpu'!=model or saved['version']!=data['version']:
                raise web.HTTPConflict(text='The CPU needs a matching GPU checkpoint')
            scope=api.meter.cache_scope(key['owner'],data['parent'],root['slot'])
            payload['webos_chat']=dict(mode='branch',version=saved['version'],tokens=saved['tokens'])
        else:
            scope=api.meter.cache_scope(key['owner'],job,'cold')
            payload['webos_chat']=dict(mode='cold')
        inner=f'pcc-read-v1.{scope}.automatic.'+hashlib.sha256(metering.encode(payload)).hexdigest()
    # Unique cache scope per answer. The conversation reference groups its receipts.
    conversation=uuid.UUID(data['conversation'])
    order=(api.meter.tariff,[model],limit,uuid.UUID(job),conversation,None)
    fingerprint=hashlib.sha256(metering.encode([payload,str(conversation),data.get('parent')])).digest()
    row=await admission.admit(api.store,key,model,payload['messages'],
        sum(len(m['content']) for m in payload['messages']),'lc-'+job,fingerprint,meter_order=order)
    if row['replay']:
        # The gateway owns replay of finalized document edits.
        if row['status']=='completed' and row['response'] and not row['response']['choices'][0]['message'].get('tool_calls'):
            return row['response']
        raise web.HTTPConflict(text='This turn was already submitted.')
    terminal='failed'
    try:
        payload['prompt_cache_key']=api.meter.binding(row['id'],limit,inner)
        if cpu:
            reply=await dispatch_cpu(api,group,payload)
        else:
            reply,_=await api.upstream(payload)
        async with reply:
            if reply.status!=200:
                raise web.HTTPConflict(text='Worker declined the request')
            result=await reply.json()
            slot=reply.headers.get('x-pcc-slot' if cpu else 'x-litellm-model-id')
        choice=result['choices'][0]
        message=choice['message']
        if not message.get('content') and not (payload.get('tools') and message.get('tool_calls')):
            raise web.HTTPConflict(text='Empty reply')
        if slot not in group['deployments'] or None in usage(result):
            raise web.HTTPConflict(text='Missing worker usage')
        result['model']=model
        await asyncio.to_thread(placement.record,api.store,row,model,slot,uuid.UUID(job),conversation)
        _, cancelled = await admission.joined(api.persist,row,result,len(message.get('content') or json.dumps(message)))
        terminal=None
        if cancelled is not None:
            raise cancelled
        for _ in range(100):
            entries=await asyncio.to_thread(receipt,api.store,key['owner'],key['id'],job)
            if entries and not entries[0]['pending']:
                if entries[0]['status']=='completed':
                    return result
                break
            await asyncio.sleep(.15)
        raise web.HTTPConflict(text='Check this turn in receipts.')
    except asyncio.CancelledError:
        if terminal is not None:
            terminal='cancelled'
        raise
    finally:
        if terminal:
            await admission.finish(api.store,row,terminal)

async def start(api):
    secret=(Path(os.environ['CREDENTIALS_DIRECTORY'])/'chat-dispatch').read_bytes()
    async def dispatch(request):
        raw=await request.read()
        if not hmac.compare_digest(request.headers.get('X-Chat-Proof',''),hmac.digest(secret,raw,'sha256').hex()):
            raise web.HTTPUnauthorized()
        data=json.loads(raw)
        if abs(time.time()-data['time'])>30:
            raise web.HTTPForbidden()
        job=str(uuid.UUID(data['job']))
        owner=data['owner']
        op=data['op']
        if op == 'execute' and drain.closed(api):
            return web.Response(status=503, text='service_draining', headers=drain.RETRY)
        if op=='rates':
            return web.json_response(await asyncio.to_thread(catalog.prices,api.store,api.meter.tariff))
        task_key=(owner,job)
        if op=='cancel':
            task=TASKS.get(task_key)
            if task: task.cancel()
            return web.json_response({'cancelled':bool(task)})
        try:
            key=await asyncio.to_thread(identity,api.store,secret,owner)
            if op=='receipts':
                items=await asyncio.to_thread(receipt,api.store,owner,key['id'],conversation=job)
                return web.json_response(items)
            if op=='checkpoint':
                row,saved=await checkpoint(api,key,job)
                return web.json_response(dict(model=row['grp'],version=saved['version']))
            model=data['body']['model']
            if op!='execute' or model not in api.metered_models or api.worker_groups[model].get('maintenance'):
                raise web.HTTPBadRequest()
            if task_key in TASKS:
                raise web.HTTPConflict(text='Turn in progress')
            task=TASKS[task_key]=asyncio.create_task(execute(api,key,job,data))
            try:
                return web.json_response(await task)
            except asyncio.CancelledError:
                raise web.HTTPConflict(text='Cancelled')
            finally:
                TASKS.pop(task_key,None)
        except InferenceError as exc:
            return web.Response(status=exc.status,text=exc.code)
        except web.HTTPException:
            if op=='execute':
                items=await asyncio.to_thread(receipt,api.store,owner,key['id'],job)
                if items and items[0]['status']=='insufficient_cc':
                    return web.Response(status=402,text='insufficient_cc')
            raise

    app=web.Application(client_max_size=24*1024*1024)
    drain.observe(api, app)
    app.router.add_post('/',dispatch)
    runner=web.AppRunner(app,access_log=None)
    await runner.setup()
    await web.UnixSite(runner,str(SOCKET)).start()
    SOCKET.chmod(0o600)
    return runner
