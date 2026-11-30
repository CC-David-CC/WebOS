"""The normal signed gateway issues preview access. The HTTP file path enforces it again."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
import time

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from app_previews import ACTIVATE, COOKIE, AppPreviews, configured_apps
from webos_storage.policy import Denied


class PreviewConfigTests(unittest.TestCase):
    def test_release_and_operator_must_agree(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(configured_apps(root, ''), [])
            profile = {'accountCanaries': ['contracts'], 'apps': ['files', 'contracts'], 'offlineCache': False}
            (root / 'viewer-profile.json').write_text(json.dumps(profile))
            self.assertEqual(configured_apps(root, 'contracts'), ['contracts'])
            with self.assertRaises(ValueError):
                configured_apps(root, '')
            for field, value in [('apps', ['files']), ('offlineCache', True), ('accountCanaries', ['contracts', 'contracts'])]:
                (root / 'viewer-profile.json').write_text(json.dumps({**profile, field: value}))
                with self.assertRaises(ValueError):
                    configured_apps(root, 'contracts')


class PreviewHTTPTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.origin = 'https://ksu.codes'
        self.previews = AppPreviews(['contracts'], None, self.origin)
        self.first = SimpleNamespace(kind='registered', sid='session1', deadline=time.time() + 20)
        self.second = SimpleNamespace(kind='registered', sid='session2', deadline=time.time() + 20)
        self.allowed = {self.first.sid}
        self.previews.available = lambda principal, app: principal.sid in self.allowed and app in self.previews.apps
        app = web.Application()
        app.router.add_post(ACTIVATE, self.previews.activate)

        async def assets(request):
            return web.Response(text=await self.previews.asset(request, request.match_info['tail']))

        app.router.add_get('/{tail:.*}', assets)
        self.client = TestClient(TestServer(app))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)
        self.headers = {'Host': 'ksu.codes', 'Origin': self.origin}
        self.path = 'assets/desktop/apps/contracts/' + 'd' * 64 + '/index.mjs'

    def issue(self, principal):
        return self.previews.dispatch(principal, {'resource': 'app-previews', 'operation': 'open', 'app': 'contracts'})['ticket']

    async def redeem(self, ticket, **override):
        headers = {**self.headers, 'Authorization': 'WebOS-Preview ' + ticket, **override}
        return await self.client.post(ACTIVATE, headers=headers)

    async def test_launcher_command_and_raw_asset_access(self):
        catalog = {'resource': 'app-previews', 'operation': 'list'}
        self.assertEqual(self.previews.dispatch(self.first, catalog), {'apps': ['contracts']})
        self.assertEqual(self.previews.dispatch(self.second, catalog), {'apps': []})
        with self.assertRaises(Denied):
            self.issue(self.second)
        self.assertEqual((await self.client.get('/' + self.path)).status, 403)
        self.assertEqual((await self.client.get('/assets/desktop/app.js')).status, 200)

    async def test_ticket_redemption_window_scope_and_withdrawal(self):
        ticket = self.issue(self.first)
        self.assertEqual((await self.redeem(ticket, Origin='https://example.invalid')).status, 403)
        response = await self.redeem(ticket)
        self.assertEqual(response.status, 200)
        prefix = (await response.json())['prefix']
        cookie = response.cookies[COOKIE]
        self.assertEqual(cookie['path'], prefix)
        self.assertTrue(cookie['secure'] and cookie['httponly'])
        self.assertEqual(cookie['samesite'], 'Strict')
        self.assertEqual((await self.redeem(ticket)).status, 403)
        path = prefix + self.path
        self.assertEqual((await self.client.get(path, headers=self.headers)).status, 403)
        headers = {**self.headers, 'Cookie': COOKIE + '=' + cookie.value}
        self.assertEqual((await self.client.get(path, headers=headers)).status, 200)
        another = await self.redeem(self.issue(self.first))
        other_path = (await another.json())['prefix'] + self.path
        self.assertEqual((await self.client.get(other_path, headers=headers)).status, 403)
        self.allowed.clear()
        self.assertEqual((await self.client.get(path, headers=headers)).status, 403)

    async def test_withdrawal_between_issue_and_activation(self):
        ticket = self.issue(self.first)
        self.allowed.clear()
        self.assertEqual((await self.redeem(ticket)).status, 403)
