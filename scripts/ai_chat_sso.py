"""Account-bound launch and HTTP transport for the private LibreChat service."""
import asyncio
import json
import os
import hmac
import re
import secrets
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from aiohttp import ClientSession, ClientTimeout, ClientError, DummyCookieJar, web
from webos_accounts.directory import registered_directory
from webos_storage.policy import Denied
from webos_storage.transfers import AllowanceExceeded
from webos_compute.ai_chat import normalize
from webos_compute import chat_control as control
from webos_compute.chat_router import MODEL, selection
from webos_compute.jobs import ComputeUnavailable, QueueUnavailable

PREFIX = '/ai-chat'
COOKIE = '__Secure-webos-ai-chat'
UPSTREAM = 'http://127.0.0.1:23080'
TOKEN = re.compile(r'[A-Za-z0-9_-]{43}')
ASSET = re.compile(r'/(?:assets|fonts|locales|images)/[A-Za-z0-9_@./+-]+')
MAX_BODY = 2 * 1024 * 1024
# LibreChat sends the accumulated conversation to the private provider, while
# public requests normally contain just one new user message.
MAX_PROVIDER_BODY = 16 * 1024 * 1024


@dataclass(frozen=True)
class Grant:
    subject: str
    name: str
    sid: str
    expires: float
    principal: object = None


@dataclass(frozen=True)
class BlankStart:
    """Keep only the requested editor and its original routing proof in memory."""
    app: str
    thread: str | None
    direct: bool

    @classmethod
    def from_submission(cls, start, tool_draft):
        from webos_compute.browser_tools import requested_blank
        app = requested_blank(start.get('text'))
        if not app:
            return None
        thread = start.get('conversationId')
        if thread == 'new':
            thread = None
        key = start.get('clientRequestId')
        direct = (
            start.get('isCreatedByUser') is True
            and start.get('isRegenerate') is False and start.get('isContinued') is False
            and isinstance(key, str)
            and bool(re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}', key))
            and isinstance(start.get('messageId'), str) and 0 < len(start['messageId']) <= 128
            and (bool(tool_draft) if thread is None else isinstance(thread, str) and bool(thread))
            and all(start.get(key) is None for key in (
                'editedContent', 'recoverySteerId', 'overrideParentMessageId', 'overrideConvoId',
                'responseMessageId', 'scheduledTaskId', 'scheduleId', 'scheduledFor', 'scheduleConfigRevision'))
            and not any(start.get(flag) for flag in (
                'isEdited', 'compact', 'addedConvo', 'scheduled', 'manualSkills', 'files', 'webosFileDraft',
                'isTemporary', 'error'))
        )
        return cls(app, thread if isinstance(thread, str) else None, direct)

    def matches(self, app, thread, tool_draft):
        return (self.direct and self.app == app and bool(thread)
                and (self.thread == thread if self.thread else bool(tool_draft)))


class AIChat:
    def __init__(self, accounts, origin, key_file):
        self.accounts = accounts
        self.origin = origin
        self.key = Path(key_file).read_bytes()
        if len(self.key) < 32:
            raise ValueError('AI Chat gateway key is too short')
        self.assistant = None
        self.retrieval = None
        if os.environ.get('WEBOS_OV_TENANT'):
            from webos_compute.assistant import Assistant
            from webos_compute.retrieval import Retrieval
            service = os.environ['WEBOS_CHAT_FILES_PGSERVICE']
            self.assistant = Assistant(service)
            self.retrieval = Retrieval(service)
        from webos_compute.browser_tools import BrowserTools
        self.browser_tools = BrowserTools(self, COOKIE)
        self.wordcraft = None
        executable = os.environ.get('WEBOS_WORDCRAFT_MCP')
        if executable:
            from webos_compute.wordcraft_turn import WordCraftTurns
            self.wordcraft = WordCraftTurns(self.key, executable)
            service = os.environ.get('WEBOS_CHAT_FILES_PGSERVICE')
            if service:
                from webos_compute.document_access import DocumentAccess
                self.wordcraft.access = DocumentAccess(service, self.file_principal)
                self.wordcraft.access.retrieval = self.retrieval
                self.wordcraft.access.assistant = self.assistant
                self.wordcraft.access.browser_tools = self.browser_tools
        self.tickets = {}
        self.sessions = {}
        self.turns = {}
        self.lock = threading.Lock()

    def issue(self, principal, request):
        name = request.get('username')
        if (set(request) != {'resource', 'operation', 'username'} or request['operation'] != 'launch'
                or not isinstance(name, str) or not re.fullmatch('[a-z][a-z0-9]{2,27}', name)
                or principal.kind != 'registered' or principal.deadline <= time.time()):
            raise Denied('Sign in to open AI Chat.')
        with registered_directory(self.accounts) as directory:
            if (not directory.active_session(principal.sub, principal.sid)
                    or directory.subject_for_username(name) != principal.sub):
                raise Denied('This WebOS session has ended.')
        token = secrets.token_urlsafe(32)
        with self.lock:
            now = time.monotonic()
            self.tickets = {k: v for k, v in self.tickets.items() if v.expires > now}
            if len(self.tickets) >= 4096:
                raise Denied('Too many pending launches.')
            self.tickets[token] = Grant(principal.sub, name, principal.sid, now + 30, principal)
        return {'ticket': token}

    def file_principal(self, actor):
        with self.lock:
            for grant in self.sessions.values():
                if (grant.subject,grant.sid) == (actor['subject'],actor['sid']) and grant.expires > time.monotonic():
                    break
            else:
                raise ValueError('Reopen AI Chat to use your files.')
        if self.active(grant):
            return grant.principal
        raise ValueError('Reopen AI Chat to use your files.')

    def active(self, grant):
        with registered_directory(self.accounts) as directory:
            return directory.active_session(grant.subject, grant.sid)

    async def launch(self, request):
        if request.headers.get('X-Chat-Pricing')!='metered-v1':
            raise web.HTTPConflict(text='Reload the desktop to see updated token prices.')
        if request.headers.get('Origin') != self.origin or request.content_length != 43:
            raise web.HTTPForbidden()
        token = await request.text()
        with self.lock:
            grant = self.tickets.pop(token, None)
        if not grant or grant.expires <= time.monotonic() or not await asyncio.to_thread(self.active, grant):
            raise web.HTTPUnauthorized()
        session = secrets.token_urlsafe(32)
        with self.lock:
            now = time.monotonic()
            self.sessions = {k: v for k, v in self.sessions.items() if v.expires > now}
            previous = request.cookies.get(COOKIE, '')
            self.sessions.pop(previous, None)
            if len(self.sessions) >= 8192:
                raise web.HTTPServiceUnavailable()
            self.sessions[session] = Grant(grant.subject, grant.name, grant.sid, now + 86400, grant.principal)
        response = web.Response(status=204, headers={'Cache-Control': 'no-store'})
        if self.wordcraft:
            response.headers['X-WebOS-WordCraft'] = '2' if self.wordcraft.access else '1'
        response.set_cookie(COOKIE, session, httponly=True, secure=True, samesite='Strict', path=PREFIX + '/')
        return response

    async def proxy(self, request):
        if request.method not in ('GET', 'HEAD') and request.headers.get('Origin') != self.origin:
            raise web.HTTPForbidden()
        suffix = request.raw_path[len(PREFIX):]
        path = request.path[len(PREFIX):]
        if not suffix.startswith('/') or suffix.startswith('//') or '..' in path.split('/') or '\\' in path:
            raise web.HTTPBadRequest()
        token = request.cookies.get(COOKIE, '')
        with self.lock:
            grant = self.sessions.get(token)
        if not grant or grant.expires <= time.monotonic():
            raise web.HTTPUnauthorized(text='Open AI Chat from your signed-in WebOS desktop.')
        static = request.method in ('GET', 'HEAD') and ASSET.fullmatch(path)
        if not static and not await asyncio.to_thread(self.active, grant):
            with self.lock:
                self.sessions.pop(token, None)
            raise web.HTTPUnauthorized(text='Your WebOS session has ended.')
        if request.content_length and request.content_length > MAX_BODY:
            raise web.HTTPRequestEntityTooLarge(max_size=MAX_BODY, actual_size=request.content_length)
        data = bytearray()
        async for chunk in request.content.iter_chunked(65536):
            data.extend(chunk)
            if len(data) > MAX_BODY:
                raise web.HTTPRequestEntityTooLarge(max_size=MAX_BODY, actual_size=len(data))
        owner=grant.subject
        if path=='/webos-rates' and request.method=='GET':
            rates=await asyncio.to_thread(control.call,'rates',owner,str(uuid.UUID(int=0)))
            return web.json_response(rates,headers={'Cache-Control':'no-store'})
        if path=='/webos-receipts' and request.method=='GET':
            try:
                identifier=str(uuid.UUID(request.query.get('id','')))
            except ValueError:
                raise web.HTTPBadRequest() from None
            items=await asyncio.to_thread(control.call,'receipts',owner,identifier)
            return web.json_response(items,headers={'Cache-Control':'no-store'})
        if path=='/webos-cpu/state' and request.method=='GET':
            return web.json_response(await asyncio.to_thread(control.info,owner,request.query.get('id','')),
                                     headers={'Cache-Control':'no-store'})
        if path=='/webos-cpu/cancel' and request.method=='POST':
            return web.json_response(await asyncio.to_thread(control.cancel,owner,json.loads(data)['id']))
        fork=None
        if path=='/api/convos/fork' and request.method=='POST':
            params=json.loads(data)
            if 'webosCpu' in params:
                cpu=selection(params.pop('webosCpu'))
                source=params['conversationId']
                state=await asyncio.to_thread(control.info,owner,source)
                if not cpu.endswith('-cpu') or cpu!=state.get('cpu') or state.get('branch'):
                    raise web.HTTPConflict(text='A matching GPU checkpoint is required.')
                params.update(option='directPath',excludeFiles=True,splitAtTarget=False)
                fork=(source,cpu,params['messageId'])
                data=bytearray(json.dumps(params).encode())
        headers = {k: request.headers[k] for k in ('Content-Type', 'Authorization', 'Accept', 'User-Agent',
                                                   'Last-Event-ID', 'X-LibreChat-Generation-Protocol')
                   if k in request.headers}
        stamp = str(int(time.time()))
        proof = '\n'.join((stamp, grant.subject, grant.name, request.method, suffix)).encode()
        headers.update({'X-WebOS-Subject': grant.subject, 'X-WebOS-Username': grant.name, 'X-WebOS-Time': stamp,
                        'X-WebOS-Proof': hmac.digest(self.key, proof, 'sha256').hex(), 'Origin': self.origin,
                        'Accept-Encoding': 'identity'})
        if request.method == 'POST' and re.fullmatch(r'/api/agents/chat(?:/Qwen)?/?', path, re.I):
            try:
                start = json.loads(data)
                try:
                    selected = selection(start.get('model'))
                except ValueError:
                    raise web.HTTPBadRequest(text='Choose a current Qwen model or start a new chat.') from None
                record=control.thread(owner,start.get('conversationId'))
                if record.get('original') and selected!=record['model']:
                    raise web.HTTPConflict(text='Use Return to GPU to exit this read-only branch.')
                if selected.endswith('-cpu') and record and record['model']!=selected:
                    raise web.HTTPConflict(text='Open a CPU branch from the last GPU reply.')
                start.update(model=selected, spec=selected)
                tool_draft = None
                if start.get('conversationId') in (None, 'new') and 'X-WebOS-Tool-Draft' in request.headers:
                    nonce = uuid.UUID(request.headers['X-WebOS-Tool-Draft'])
                    if not nonce.int:
                        raise ValueError('Invalid tool draft')
                    tool_draft = str(nonce)
                blank_start = BlankStart.from_submission(start, tool_draft)
                draft = start.pop('webosFileDraft',None)
                if draft is not None:
                    draft = str(uuid.UUID(draft)) if start.get('conversationId') in (None,'new') else None
                data = bytearray(json.dumps(start).encode())
                client_id = start.get('clientRequestId')
                if not isinstance(client_id, str) or not client_id or len(client_id) > 128:
                    client_id = str(uuid.uuid4())
            except (AttributeError, ValueError):
                raise web.HTTPBadRequest(text='Invalid conversation request.') from None
            # Queue references are UUIDv4-shaped, stable for one account and LibreChat retry key.
            digest = hmac.digest(self.key, (grant.subject + '\n' + client_id).encode(), 'sha256')
            job = str(uuid.UUID(bytes=digest[:16], version=4))
            turn = secrets.token_urlsafe(32)
            with self.lock:
                now = time.monotonic()
                self.turns = {k: v for k, v in self.turns.items() if v[2] > now}
                if len(self.turns) >= 8192:
                    raise web.HTTPServiceUnavailable()
                self.turns[turn] = (grant, job, now + 5600, draft, tool_draft, blank_start)
            headers['X-WebOS-Turn'] = turn
        from yarl import URL
        try:
            async with self.http.request(request.method, URL(UPSTREAM + suffix, encoded=True), headers=headers,
                                         data=bytes(data) if data else None, allow_redirects=False) as upstream:
                if upstream.status==200 and fork:
                    result=await upstream.json()
                    await asyncio.to_thread(control.fork,owner,*fork,result)
                    return web.json_response(result,headers={'Cache-Control':'no-store'})
                if upstream.status==200 and request.method=='GET' and re.fullmatch('/api/convos/[0-9a-f-]{36}',path):
                    row=control.thread(owner,path.rsplit('/',1)[1])
                    if row.get('original'):
                        result=await upstream.json()
                        result.update(model=row['model'],spec=row['model'])
                        return web.json_response(result,headers={'Cache-Control':'no-store'})
                out = web.StreamResponse(status=upstream.status, headers={'Cache-Control': 'private, no-store',
                                                                          'X-Content-Type-Options': 'nosniff'})
                for name in ('Content-Type', 'Content-Encoding', 'Content-Security-Policy',
                             'X-LibreChat-Generation-Protocol'):
                    if name in upstream.headers:
                        out.headers[name] = upstream.headers[name]
                location = upstream.headers.get('Location')
                if location and location.startswith('/') and not location.startswith('//'):
                    out.headers['Location'] = PREFIX + location
                await out.prepare(request)
                async for chunk in upstream.content.iter_any():
                    await out.write(chunk)
                await out.write_eof()
                return out
        except (ClientError, asyncio.TimeoutError):
            raise web.HTTPBadGateway(text='AI Chat is unavailable.') from None

    async def complete(self, request):
        from webos_compute.ai_chat import render
        # The external reverse proxy only publishes /ai-chat/*. This provider endpoint
        # also requires an opaque grant issued for an authenticated foreground chat turn.
        auth = request.headers.get('Authorization', '')
        bearer, _, conversation = auth[7:].partition('.')
        if not auth.startswith('Bearer ') or not TOKEN.fullmatch(bearer):
            raise web.HTTPUnauthorized()
        with self.lock:
            entry = self.turns.get(bearer)
        if not entry or entry[2] < time.monotonic():
            raise web.HTTPUnauthorized()
        grant, job, _, draft, tool_draft, blank_start = entry
        if not await asyncio.to_thread(self.active, grant):
            raise web.HTTPUnauthorized()
        if request.content_length is None or not 0 < request.content_length <= MAX_PROVIDER_BODY:
            raise web.HTTPBadRequest(text='Invalid model request size.')
        try:
            body = await request.json()
            compact = body.get('model') == MODEL + '-compact'
            if compact:
                # LibreChat selects this private alias only for its summarization call.
                digest = hmac.digest(self.key, ('compact\n'+job).encode(), 'sha256')
                job = str(uuid.UUID(bytes=digest[:16], version=4))
                body['model'] = MODEL
            payload = normalize(body)
            cpu=payload['model'].endswith('-cpu')
            if conversation and not compact:
                conversation=str(uuid.UUID(conversation))
                control.prepare(grant.subject,conversation,job,payload)
            else:
                if cpu: raise ValueError('CPU needs a conversation')
                payload['_chat']=dict(owner=grant.subject,job=job,id=str(uuid.UUID(conversation)) if conversation else job)
            if self.wordcraft and conversation and not compact and not cpu:
                thread = str(uuid.UUID(conversation))
                payload['_wordcraft'] = {'subject': grant.subject, 'sid': grant.sid,
                                          'turn': job, 'draft':draft, 'scope': grant.subject + '/' + thread}
        except (ValueError, TypeError):
            raise web.HTTPBadRequest(text='AI Chat supports text conversations with Qwen.') from None
        if '_wordcraft' in payload and tool_draft:
            actor = payload['_wordcraft']
            actor['tool_draft'] = tool_draft
            await self.browser_tools.wait_for_connection(actor, timeout=2.0)
        # Cancelling to_thread does not stop its worker. Pass only a liveness
        # check to the foreground blank command, evaluated on the event loop.
        # Never infer a Stop target from the conversation id alone.
        blank_live = None
        latest = payload['messages'][-1]
        from webos_compute.browser_tools import NO_BLANK, requested_blank
        target = requested_blank(latest['content']) if not compact and latest['role'] == 'user' else None
        # A regenerated reply, a transformed message or an old transcript
        # cannot create a fresh foreground request. No model fallback.
        refused = bool(blank_start or target) and not (
            blank_start and blank_start.matches(target, conversation, tool_draft))
        if not refused and target:
            provider = asyncio.current_task()
            finished = False

            def blank_live():
                transport = request.transport
                return (not finished and not provider.cancelling() and transport is not None
                        and not transport.is_closing() and time.monotonic() < min(grant.expires, entry[2]))

            payload['_blank_live'] = blank_live
        # The public inference meter owns the only charge, including summaries.
        try:
            if blank_live and not blank_live():
                raise asyncio.CancelledError
            if refused:
                status = {'text': NO_BLANK, 'finish': 'stop', 'usage': {}}
            else:
                status=await asyncio.to_thread(render, payload, wordcraft=self.wordcraft)
            if blank_live and not blank_live():
                raise asyncio.CancelledError
        except control.Unavailable as exc:
            code=exc.args[1] if len(exc.args)>1 else 400
            if code==402:
                message='Insufficient CC for the requested token limit. Reduce the output limit or add credit.'
            elif b'Cancelled' in exc.args:
                message='Cancelled. Check receipts for measured usage.'
            elif code==429:
                message='The account or worker is busy. Try again in a moment.'
            else:
                message='Qwen could not complete the request. Check receipts before retrying.'
            return web.json_response({'error':{'message':message,'type':'invalid_request_error'}},status=402 if code==402 else 400)
        except (ValueError, OSError, KeyError):
            raise web.HTTPBadRequest(text='Check receipts before retrying. The reply or document could not be confirmed.') from None
        finally:
            finished = True
            if cpu and conversation:
                control.set_state(grant.subject,conversation,job,'finished')
        if conversation and not compact:
            control.settle(grant.subject,conversation,job,status)
        base = {'id': 'chatcmpl-' + job, 'created': int(time.time()), 'model': payload['model']}
        choice = {'index': 0, 'finish_reason': status.get('finish', 'stop')}
        if not body.get('stream'):
            return web.json_response({**base, 'object': 'chat.completion', 'usage': status.get('usage', {}),
                                      'choices': [{**choice, 'message': {'role': 'assistant', 'content': status['text']}}]})
        # Release content only after the existing ledger has acknowledged settlement.
        piece = {**base, 'object': 'chat.completion.chunk'}
        chunks = [{**piece, 'choices': [{'index': 0, 'delta': {'role': 'assistant', 'content': status['text']},
                                          'finish_reason': None}]},
                  {**piece, 'choices': [{**choice, 'delta': {}}], 'usage': status.get('usage', {})}]
        return web.Response(content_type='text/event-stream',
                            text=''.join('data: ' + json.dumps(x) + '\n\n' for x in chunks) + 'data: [DONE]\n\n')

    async def document_ticket(self, request):
        with self.lock:
            grant = self.sessions.get(request.cookies.get(COOKIE, ''))
        if not grant or grant.expires <= time.monotonic() or not await asyncio.to_thread(self.active, grant):
            raise web.HTTPUnauthorized()
        deadline = time.monotonic() + 18
        while self.wordcraft and time.monotonic() < deadline:
            ticket = self.wordcraft.ticket_for(grant)
            if ticket:
                with self.wordcraft.lock:
                    pending = self.wordcraft.pending.get(ticket)
                    thread = pending.actor['scope'].rsplit('/',1)[1] if pending and pending.actor else None
                return web.json_response({'ticket': ticket,'thread':thread}, headers={'Cache-Control': 'no-store'})
            await asyncio.sleep(.3)
        return web.Response(status=204, headers={'Cache-Control': 'no-store'})

    def register(self, app, jobs):
        if jobs is None or jobs.billing == 'legacy' or 'ai-chat' not in jobs.routes:
            raise ValueError('Enable the paid AI Chat worker before starting the launcher.')
        self.jobs = jobs
        app.router.add_post('/internal-ai-chat/v1/chat/completions', self.complete)
        async def transport(_app):
            self.http = ClientSession(cookie_jar=DummyCookieJar(), auto_decompress=False,
                                      timeout=ClientTimeout(total=5600, connect=5))
            try:
                yield
            finally:
                await self.http.close()
        app.cleanup_ctx.append(transport)
        if self.retrieval:
            app.cleanup_ctx.append(self.retrieval.lifecycle)
            app.router.add_get(PREFIX + '/webos-tools', self.browser_tools.connect)
            app.on_shutdown.append(self.browser_tools.close)
        app.router.add_post(PREFIX + '/webos-session', self.launch)
        if self.wordcraft:
            app.router.add_get(PREFIX + '/webos-document-ticket', self.document_ticket)
        app.router.add_route('*', PREFIX + '/{tail:.*}', self.proxy)
