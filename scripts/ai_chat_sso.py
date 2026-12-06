"""Account-bound launch and HTTP transport for the private LibreChat service."""
import asyncio
import hashlib
import hmac
import re
import secrets
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from aiohttp import ClientSession, ClientTimeout, ClientError, DummyCookieJar, web
from webos_accounts.directory import registered_directory
from webos_storage.policy import Denied

PREFIX = '/ai-chat'
COOKIE = '__Secure-webos-ai-chat'
UPSTREAM = 'http://127.0.0.1:23080'
TOKEN = re.compile(r'[A-Za-z0-9_-]{43}')
ASSET = re.compile(r'/(?:assets|fonts|locales|images)/[A-Za-z0-9_@./+-]+')
MAX_BODY = 2 * 1024 * 1024


@dataclass(frozen=True)
class Grant:
    subject: str
    name: str
    sid: str
    expires: float


class AIChat:
    def __init__(self, accounts, origin, key_file):
        self.accounts = accounts
        self.origin = origin
        self.key = Path(key_file).read_bytes()
        if len(self.key) < 32:
            raise ValueError('AI Chat gateway key is too short')
        self.tickets = {}
        self.sessions = {}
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
            self.tickets[token] = Grant(principal.sub, name, principal.sid, now + 30)
        return {'ticket': token}

    def active(self, grant):
        with registered_directory(self.accounts) as directory:
            return directory.active_session(grant.subject, grant.sid)

    async def launch(self, request):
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
            self.sessions[session] = Grant(grant.subject, grant.name, grant.sid, now + 86400)
        response = web.Response(status=204, headers={'Cache-Control': 'no-store'})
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
        headers = {k: request.headers[k] for k in ('Content-Type', 'Authorization', 'Accept', 'Last-Event-ID')
                   if k in request.headers}
        stamp = str(int(time.time()))
        proof = '\n'.join((stamp, grant.subject, grant.name, request.method, suffix)).encode()
        headers.update({'X-WebOS-Subject': grant.subject, 'X-WebOS-Username': grant.name, 'X-WebOS-Time': stamp,
                        'X-WebOS-Proof': hmac.digest(self.key, proof, 'sha256').hex(), 'Origin': self.origin,
                        'Accept-Encoding': 'identity'})
        from yarl import URL
        try:
            async with self.http.request(request.method, URL(UPSTREAM + suffix, encoded=True), headers=headers,
                                         data=bytes(data) if data else None, allow_redirects=False) as upstream:
                out = web.StreamResponse(status=upstream.status, headers={'Cache-Control': 'private, no-store',
                                                                          'X-Content-Type-Options': 'nosniff'})
                for name in ('Content-Type', 'Content-Encoding', 'Content-Security-Policy'):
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

    def register(self, app):
        async def transport(_app):
            self.http = ClientSession(cookie_jar=DummyCookieJar(), auto_decompress=False,
                                      timeout=ClientTimeout(total=600, connect=5))
            try:
                yield
            finally:
                await self.http.close()
        app.cleanup_ctx.append(transport)
        app.router.add_post(PREFIX + '/webos-session', self.launch)
        app.router.add_route('*', PREFIX + '/{tail:.*}', self.proxy)
