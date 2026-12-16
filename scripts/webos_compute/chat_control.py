"""Private link from the signed-in WebOS compute queue to the fleet."""
from contextlib import closing,contextmanager
import sqlite3
import uuid
from aiohttp import web
import hashlib
import hmac
import http.client
import json
import os
from pathlib import Path
import socket
import time


class Channel(http.client.HTTPConnection):
    def connect(self):
        self.sock=socket.socket(socket.AF_UNIX)
        self.sock.settimeout(self.timeout)
        self.sock.connect(os.environ.get('WEBOS_CHAT_DISPATCH_SOCKET','/run/webos-chat-dispatch/dispatch.sock'))


class Unavailable(ValueError):
    pass


def call(op,owner,job,**options):
    key=(Path(os.environ['CREDENTIALS_DIRECTORY'])/'chat-dispatch').read_bytes()
    raw=json.dumps(dict(time=time.time(),op=op,owner=owner,job=job,**options)).encode()
    channel=Channel('localhost',timeout=5420 if op=='execute' else 8)
    try:
        channel.request('POST','/',raw,{'X-Chat-Proof':hmac.digest(key,raw,'sha256').hex()})
        response=channel.getresponse()
        data=response.read(2*1024*1024+1)
        if response.status!=200:
            raise Unavailable('Chat dispatch failed', response.status, data[:100])
        return json.loads(data)
    except (OSError, http.client.HTTPException) as exc:
        raise Unavailable('No response from private dispatch') from exc
    finally:
        channel.close()


@contextmanager
def db():
    root=Path(os.environ['WEBOS_CHAT_STATE'])
    with closing(sqlite3.connect(root/'threads.db',timeout=5)) as con:
        con.row_factory=sqlite3.Row
        with con:
            con.execute("""CREATE TABLE IF NOT EXISTS threads(
              owner TEXT, id TEXT, model TEXT, job TEXT, reply TEXT, original TEXT, parent TEXT,
              version TEXT, anchor TEXT, depth INTEGER DEFAULT 0, PRIMARY KEY(owner,id))""")
            con.execute("""CREATE TABLE IF NOT EXISTS tasks(
              job TEXT PRIMARY KEY, owner TEXT, id TEXT, state TEXT, started INTEGER)""")
            yield con


def thread(owner,identifier):
    if not identifier or identifier=='new':
        return {}
    with db() as con:
        row=con.execute("SELECT * FROM threads WHERE owner=? AND id=?",(owner,identifier)).fetchone()
        return dict(row) if row else {}


def digest(text):
    return hashlib.sha256(text.strip().encode()).hexdigest()


def check(owner,record):
    if not record.get('job') or not record['model'].endswith('-gpu'):
        return None
    try:
        return call('checkpoint',owner,record['job'])
    except (OSError,ValueError,http.client.HTTPException):
        return None


def info(owner,identifier):
    row=thread(owner,identifier)
    with db() as con:
        job=con.execute("""SELECT state FROM tasks WHERE owner=? AND id=? AND started>?
            AND state IN ('queued','running','cancelling') ORDER BY started DESC LIMIT 1""",
            (owner,identifier,int(time.time())-5560)).fetchone()
    result=dict(model=row.get('model'),branch=row.get('original'),anchor=row.get('anchor'))
    if job:
        result.update(busy={'running':'CPU working…','queued':'Queued…','cancelling':'Cancelling…'}[job[0]],running=True)
    if row.get('model','').endswith('-cpu'):
        result.update(cpu=row['model'])
    elif ready:=check(owner,row):
        result.update(cpu=ready['model'][:-3]+'cpu')
    return result


def cancel(owner,identifier):
    with db() as con:
        job=con.execute("""SELECT job FROM tasks WHERE owner=? AND id=? AND state IN ('queued','running','cancelling')
            ORDER BY started DESC LIMIT 1""",(owner,identifier)).fetchone()
        if job:
            con.execute("UPDATE tasks SET state='cancelling' WHERE job=?",(job[0],))
    if job:
        call('cancel',owner,job[0])
    return dict(cancelled=bool(job))


def set_state(owner,identifier,job,state):
    with db() as con:
        if state=='queued':
            con.execute('INSERT OR IGNORE INTO tasks VALUES (?,?,?,?,?)',(job,owner,identifier,state,int(time.time())))
        elif state=='running':
            if not con.execute("UPDATE tasks SET state='running' WHERE job=? AND owner=? AND state='queued'",(job,owner)).rowcount:
                raise ValueError('Cancelled or already running')
        else:
            row = con.execute("SELECT state FROM tasks WHERE job=? AND owner=?", (job,owner)).fetchone()
            cancelled = bool(row and row[0]=='cancelling')
            con.execute("UPDATE tasks SET state=? WHERE job=? AND owner=?",(state,job,owner))
            con.execute('DELETE FROM tasks WHERE started<?',(int(time.time())-86400,))
            return cancelled


def fork(owner,source,cpu,anchor,result):
    record=thread(owner,source)
    saved=check(owner,record)
    if not saved or saved['model'][:-3]+'cpu'!=cpu:
        raise web.HTTPConflict(text='Refresh this GPU conversation.')
    target=str(uuid.UUID(result['conversation']['conversationId']))
    messages=result['messages']
    by_id={m['messageId']:m for m in messages}
    leaves=set(by_id)-{m.get('parentMessageId') for m in messages}
    if len(leaves)!=1:
        raise web.HTTPConflict(text='Select a single GPU conversation.')
    end=leaves.pop()
    last=by_id[end]
    text=last.get('text') or ''.join(c.get('text','') for c in last.get('content',[]) if c.get('type')=='text')
    if last.get('isCreatedByUser') or digest(text)!=record['reply']:
        raise web.HTTPConflict(text='Choose the last completed GPU answer.')
    with db() as con:
        con.execute('''INSERT INTO threads(owner,id,model,original,parent,version,anchor,depth)
             VALUES(?,?,?,?,?,?,?,?)''',(owner,target,cpu,source,record['job'],saved['version'],end,len(messages)))
    result['conversation'].update(model=cpu,spec=cpu)


def prepare(owner,identifier,job,payload):
    row=thread(owner,identifier)
    model=payload['model']
    meta=payload['_chat']=dict(owner=owner,job=job,id=identifier)
    if row.get('original') and row['model']!=model:
        raise ValueError('Read-only branch')
    if not model.endswith('-cpu'):
        return
    if row and row['model']!=model:
        raise ValueError('Select a CPU branch first.')
    if row.get('original'):
        meta.update(parent=row['parent'],version=row['version'])
    visible=[m for m in payload['messages'] if m['role'] in ('user','assistant')]
    if not row and len(visible)!=1:
        raise ValueError('Start a new chat or branch.')
    suffix=visible[row.get('depth',0):]
    if not suffix or len(suffix)%2==0 or any(m['role']!=('assistant' if i%2 else 'user') for i,m in enumerate(suffix)):
        raise ValueError('Conversation history changed.')
    payload['messages']=suffix
    payload['max_tokens']=min(payload.get('max_tokens',128),128)
    set_state(owner,identifier,job,'queued')


def settle(owner,identifier,job,status):
    model=status.get('_worker')
    if not model:
        return
    with db() as con:
        con.execute('''INSERT INTO threads(owner,id,model,job,reply) VALUES (?,?,?,?,?)
            ON CONFLICT(owner,id) DO UPDATE SET model=excluded.model,job=excluded.job,reply=excluded.reply''',
            (owner,identifier,model,job,digest(status['text'])))


def generate(meta,body):
    cpu=body['model'].endswith('-cpu')
    if cpu:
        set_state(meta['owner'],meta['id'],meta['job'],'running')
    return call('execute',meta['owner'],meta['job'],body=body,conversation=meta["id"],
                parent=meta.get('parent'),version=meta.get('version'))
