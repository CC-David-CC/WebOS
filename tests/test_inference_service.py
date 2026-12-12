import os
from unittest import TestCase
from unittest.mock import patch

from aiohttp import web
from webos_inference import InferenceAPI, configured
from webos_inference.__main__ import application, main


class ServiceRoles(TestCase):
    def test_management_keeps_account_access_without_registering_meter_or_http(self):
        with patch.dict(os.environ, {"WEBOS_INFERENCE_ROLE":"management",
                                    "WEBOS_INFERENCE_PGSERVICE":"test"}, clear=True):
            api = configured()
            app = web.Application()
            api.register(app)
            self.assertEqual(api.store.service, "test")
            self.assertTrue(callable(api.store.manage))
            self.assertFalse(app.cleanup_ctx)
            self.assertFalse(list(app.router.routes()))
            with self.assertRaises(RuntimeError):
                application()

    def test_standalone_requires_meter_and_binds_only_loopback(self):
        env = {"WEBOS_INFERENCE_ROLE":"standalone", "WEBOS_INFERENCE_PGSERVICE":"test",
               "WEBOS_INFERENCE_HTTP_PORT":"38555"}
        api = InferenceAPI(None, "http://localhost", "local", {"qwen4-sample-gpu":{"deployments":["gpu"]}})
        with patch.dict(os.environ, env, clear=True), patch.object(
                InferenceAPI, "configured", return_value=api), patch.object(web, "run_app") as launch:
            with self.assertRaises(RuntimeError):
                main()
            launch.assert_not_called()
            api.meter, api.meter_port = object(), 38554
            main()
            self.assertEqual(launch.call_args.kwargs["host"], "127.0.0.1")
            self.assertEqual(launch.call_args.kwargs["port"], 38555)
            app = launch.call_args.args[0]
            self.assertEqual(len(app.cleanup_ctx), 1)
            self.assertEqual({r.resource.canonical for r in app.router.routes()}, {
                "/v1/models", "/v1/chat/completions", "/v1/worker-placement",
                "/v1/tip-queue", "/v1/goal-usage", "/v1/chat-cache"})
