"""Serve staged application bundles through a currently enrolled WebOS session."""
import asyncio
from dataclasses import dataclass
import json
import re
import secrets
import threading
import time
from urllib.parse import urlsplit

from aiohttp import web
from webos_storage.policy import Denied

ACTIVATE = '/api/app-previews/activate'
COOKIE = 'webos_preview'
NO_STORE = {'Cache-Control': 'private, no-store', 'Referrer-Policy': 'no-referrer'}


def configured_apps(public_root, setting):
    path = public_root / 'viewer-profile.json'
    if path.is_symlink():
        raise ValueError('A direct viewer profile is required')
    profile = json.loads(path.read_bytes()) if path.exists() else {}
    declared = profile.get('accountCanaries', [])
    configured = setting.split(',') if setting else []
    if (not isinstance(declared, list) or len(declared) > 21 or
            any(not isinstance(app, str) or not re.fullmatch('[a-z][a-z0-9-]{0,31}', app) for app in declared)
            or sorted(set(declared)) != sorted(declared) or sorted(declared) != sorted(configured)
            or any(app not in profile.get('apps', []) for app in declared) or declared and profile.get('offlineCache')):
        raise ValueError('Account preview apps must match the staged online viewer')
    return declared


@dataclass(frozen=True)
class Admission:
    principal: object
    app: str
    expires: float


class AppPreviews:
    def __init__(self, apps, store, origin):
        self.apps = frozenset(apps)
        self.store = store
        self.origin = origin
        self.host = urlsplit(origin).netloc
        self.secure = urlsplit(origin).scheme == 'https'
        self.lock = threading.Lock()
        self.tickets = {}
        self.windows = {}

    def available(self, principal, app):
        if app not in self.apps or principal.kind != 'registered':
            return False
        with self.store.tree(principal) as db:
            return db.execute('SELECT webos_files.preview_available(%s)', (app,)).fetchone() == (True,)

    def require(self, principal, app):
        if not self.available(principal, app):
            raise Denied('Application preview unavailable')

    def _expire(self, now):
        self.tickets = {k: v for k, v in self.tickets.items() if v.expires > now}
        self.windows = {k: v for k, v in self.windows.items() if v[1].expires > now}

    def dispatch(self, principal, request):
        if request == {'resource': 'app-previews', 'operation': 'list'}:
            return {'apps': sorted(app for app in self.apps if self.available(principal, app))}
        app = request.get('app')
        if (set(request) != {'resource', 'operation', 'app'} or request['resource'] != 'app-previews'
                or request['operation'] != 'open' or not isinstance(app, str)):
            raise Denied('Invalid application preview request')
        self.require(principal, app)
        with self.lock:
            now = time.time()
            self._expire(now)
            if len(self.tickets) >= 512 or sum(v.principal.sid == principal.sid for v in self.tickets.values()) >= 12:
                raise Denied('Too many pending preview windows')
            token = secrets.token_urlsafe(32)
            self.tickets[token] = Admission(principal, app, min(principal.deadline, now + 20))
        return {'ticket': token}

    async def activate(self, request):
        authorization = request.headers.getall('Authorization', [])
        if (request.raw_path != ACTIVATE or request.headers.getall('Origin', []) != [self.origin]
                or request.headers.getall('Host', []) != [self.host] or request.can_read_body or len(authorization) != 1):
            raise web.HTTPForbidden(headers=NO_STORE)
        header = re.fullmatch(r'WebOS-Preview ([A-Za-z0-9_-]{43})', authorization[0])
        if not header:
            raise web.HTTPForbidden(headers=NO_STORE)
        with self.lock:
            self._expire(time.time())
            admission = self.tickets.pop(header[1], None)
        if not admission:
            raise web.HTTPForbidden(headers=NO_STORE)
        await self._check(admission)
        with self.lock:
            now = time.time()
            self._expire(now)
            if len(self.windows) >= 1024 or sum(v.principal.sid == admission.principal.sid for _, v in self.windows.values()) >= 64:
                raise web.HTTPTooManyRequests(headers=NO_STORE)
            # This cookie serves only this session's app code. The database
            # rechecks the current login, its key and its app grant on each read.
            path_id = secrets.token_hex(16)
            secret = secrets.token_urlsafe(32)
            self.windows[path_id] = (secret, Admission(admission.principal, admission.app, now + 900))
        prefix = '/app-previews/' + path_id + '/'
        response = web.json_response({'prefix': prefix}, headers=NO_STORE)
        response.set_cookie(COOKIE, secret, httponly=True, secure=self.secure, samesite='Strict', path=prefix, max_age=900)
        return response

    async def _check(self, admission):
        try:
            await asyncio.to_thread(self.require, admission.principal, admission.app)
        except Denied:
            raise web.HTTPForbidden(headers=NO_STORE) from None

    async def asset(self, request, name):
        parts = name.split('/')
        if parts[:1] == ['app-previews']:
            if (len(parts) < 8 or not re.fullmatch('[0-9a-f]{32}', parts[1]) or parts[2:5] != ['assets', 'desktop', 'apps']
                    or parts[5] not in self.apps or not re.fullmatch('[0-9a-f]{64}', parts[6])
                    or request.headers.getall('Host', []) != [self.host]):
                raise web.HTTPNotFound(headers=NO_STORE)
            with self.lock:
                entry = self.windows.get(parts[1])
            cookie = request.cookies.get(COOKIE, '')
            if (not entry or entry[1].app != parts[5] or entry[1].expires <= time.time()
                    or not re.fullmatch('[A-Za-z0-9_-]{43}', cookie) or not secrets.compare_digest(cookie, entry[0])):
                raise web.HTTPForbidden(headers=NO_STORE)
            await self._check(entry[1])
            return '/'.join(parts[2:])
        if len(parts) >= 4 and parts[:3] == ['assets', 'desktop', 'apps'] and parts[3] in self.apps:
            raise web.HTTPForbidden(headers=NO_STORE)
        return name
