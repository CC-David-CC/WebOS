"""Redeem registered desktop launches and import exact account-file snapshots into Moodle."""
import asyncio
import hmac
import os
from pathlib import Path
import secrets
import threading
import time
from urllib.parse import urlsplit

from aiohttp import web
from webos_accounts.directory import registered_directory
from webos_storage.policy import Denied

MAX_FILE = 32 * 1024 * 1024


class MoodleBridge:
    def __init__(self, accounts, store, origin, keyfile):
        url = urlsplit(origin)
        loopback = url.scheme == 'http' and url.hostname in ('127.0.0.1','localhost')
        if ((url.scheme != 'https' and not loopback) or not url.hostname or url.path or url.query or url.fragment
                or url.username is not None or url.password is not None):
            raise ValueError('Configure the HTTPS Moodle origin.')
        self.origin = origin
        self.accounts = accounts
        self.store = store
        self.secret = Path(keyfile).read_text().strip()
        if len(self.secret) < 43:
            raise ValueError('Configure a Moodle bridge credential.')
        self.lock = threading.Lock()
        self.tickets = {}
        self.sessions = {}

    def active(self, principal):
        with registered_directory(self.accounts) as users:
            return users.active_session(principal.sub, principal.sid)

    def remember(self, entries, value, lifetime):
        now = time.monotonic()
        with self.lock:
            for key in [k for k, (_, expiry) in entries.items() if expiry <= now]:
                del entries[key]
            if len(entries) >= 8192:
                raise Denied('Too many Moodle launches.')
            key = secrets.token_urlsafe(32)
            entries[key] = value, now + lifetime
            return key

    def launch(self, principal, request):
        if (principal.kind != 'registered' or set(request) != {'resource','operation','username'}
                or request['operation'] != 'launch' or not isinstance(request['username'],str)):
            raise Denied('Open Moodle from a registered account.')
        with registered_directory(self.accounts) as users:
            if not users.active_session(principal.sub,principal.sid) or users.subject_for_username(request['username']) != principal.sub:
                raise Denied('Sign in to WebOS.')
        return {'origin':self.origin,'ticket':self.remember(self.tickets,(principal,request['username']),45)}

    def dispatch(self, action, data):
        if action == 'exchange':
            with self.lock:
                entry = self.tickets.pop(data['ticket'],None)
            if not entry or entry[1] <= time.monotonic():
                raise Denied('Open Moodle again from Apps.')
            principal, username = entry[0]
            if not self.active(principal):
                raise Denied('Your WebOS session has ended.')
            return web.json_response({'subject':principal.sub,'username':username,
                                      'session':self.remember(self.sessions,principal,8*3600)})
        with self.lock:
            entry = self.sessions.get(data['session'])
        if not entry or entry[1] <= time.monotonic() or not self.active(entry[0]):
            raise Denied('Open Moodle again from Apps.')
        principal = entry[0]
        if action == 'session':
            return web.json_response({'subject':principal.sub})
        path = data['path']
        if not isinstance(path,str):
            raise ValueError('Invalid file path.')
        if action == 'list':
            rows = []
            for item in self.store.list(principal,path):
                child = '/'.join(filter(None,(path,item['name'])))
                row = dict(name=item['name'],path=child,directory=item['directory'])
                if not item['directory']:
                    if item['bytes'] > MAX_FILE:
                        continue
                    row.update(self.store.file_version(principal,child,maximum_bytes=MAX_FILE))
                rows.append(row)
            return web.json_response({'files':rows})
        if action == 'copy':
            snapshot = self.store.read(principal,path,maximum_bytes=MAX_FILE)
            if (snapshot['acceptedRevision'],snapshot['sha256']) != (data['revision'],data['sha256']):
                raise web.HTTPConflict(text='The file changed. Select its latest saved revision.')
            return web.Response(body=snapshot['bytes'],content_type='application/octet-stream')
        raise ValueError('Unknown Moodle operation.')

    async def handle(self, request):
        if not hmac.compare_digest(request.headers.get('Authorization',''), 'Bearer '+self.secret):
            raise web.HTTPForbidden()
        try:
            return await asyncio.to_thread(self.dispatch,request.match_info['action'],await request.json())
        except Denied:
            raise web.HTTPForbidden(text='Open Moodle from your signed-in desktop.') from None
        except (KeyError,TypeError,ValueError,FileNotFoundError):
            raise web.HTTPBadRequest(text='The selected account file or request is unavailable.') from None

    async def serve(self, app):
        private = web.Application(client_max_size=16384)
        private.router.add_post('/{action}',self.handle)
        runner = web.AppRunner(private,access_log=None)
        await runner.setup()
        try:
            await web.TCPSite(runner,'127.0.0.1',int(os.getenv('WEBOS_MOODLE_BRIDGE_PORT','23958'))).start()
            yield
        finally:
            await runner.cleanup()
