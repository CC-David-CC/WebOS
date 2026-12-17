"""A signing/account gateway can share the API database without owning jobs."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import run_development as server
from webos_inference.store import Store

EXTERNAL = {'WEBOS_INFERENCE_ACCOUNTS_ONLY': '1', 'WEBOS_INFERENCE_PGSERVICE': 'fixture-only'}


class InferenceMode(unittest.IsolatedAsyncioTestCase):
    def test_existing_mode_is_unchanged(self):
        for value in (None, object()):
            with patch.dict(os.environ, {}, clear=True), patch.object(
                server, 'configured_inference', return_value=value
            ) as make:
                self.assertEqual(server.gateway_inference(), (value, value))
                make.assert_called_once_with()

    def test_fail_if_ambiguous(self):
        for opts in ({'WEBOS_INFERENCE_ACCOUNTS_ONLY': '1'},
                     {**EXTERNAL, 'WEBOS_INFERENCE_ACCOUNTS_ONLY': 'yes'}):
            with patch.dict(os.environ, opts, clear=True):
                with self.assertRaises(ValueError):
                    server.gateway_inference()

    def test_account_store_uses_the_existing_service(self):
        with patch.dict(os.environ, EXTERNAL, clear=True), patch.object(
            server, 'configured_inference', side_effect=AssertionError('unexpected public API')
        ):
            account, routes = server.gateway_inference()
            self.assertIsInstance(account.store, Store)
            self.assertEqual(account.store.service, 'fixture-only')
            self.assertIsNone(routes)
            gateway = server.compute_gateway_type(None, None, inference=account)
            self.assertNotEqual(gateway, server.FileGateway)

    async def test_start_stop_does_not_take_over_ongoing_inference(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, EXTERNAL, clear=True), \
                patch.object(server, 'configured_inference', side_effect=AssertionError('unexpected public API')), \
                patch.object(Store, 'recover', side_effect=AssertionError('unrelated recovery')) as recovery:
            root = Path(d)
            public = root / 'public'
            public.mkdir()
            (public / 'index.html').write_text('<!doctype html><title>Account test</title>')
            app = await server.create_application(public, root / 'state', 'https://example.invalid')
            async with TestClient(TestServer(app)) as client:
                paths = {r.resource.canonical for r in app.router.routes()}
                self.assertIn('/healthz', paths)
                self.assertTrue(any(p.startswith('/gateway/') for p in paths))
                self.assertFalse(any(p.startswith('/v1/') for p in paths))
            recovery.assert_not_called()
