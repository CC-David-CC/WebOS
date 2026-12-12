import unittest
from unittest.mock import AsyncMock, Mock

from webos_inference import InferenceAPI, normalize
from webos_inference.store import InferenceError

CPU = "qwen4-example-cpu"
GROUPS = {CPU: {"deployments":["slot-one"]}}


class WorkerPlacement(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.api = InferenceAPI(None, "http://127.0.0.1/v1", "test", GROUPS)
        self.body = {"model":CPU, "messages":[{"role":"user","content":"question"}]}
        self.api.client = AsyncMock()

    def test_controls_and_public_tags(self):
        payload, _ = normalize(self.body, GROUPS)
        self.assertFalse(payload["chat_template_kwargs"]["enable_thinking"])
        with self.assertRaises(InferenceError):
            normalize({**self.body, "metadata":{"tags":["caller"]}},GROUPS)

    async def test_requires_deployment_proof(self):
        reply = Mock(status=200, headers={"x-litellm-model-id":"slot-other"})
        self.api.client.post.return_value = reply
        with self.assertRaises(InferenceError):
            await self.api.upstream(self.body)
        reply.close.assert_called_once()
        sent = self.api.client.post.await_args.kwargs["json"]
        self.assertEqual((sent["model"],sent["metadata"]),(CPU,{"tags":["&"+CPU]}))
        timeout = self.api.client.post.await_args.kwargs["timeout"]
        self.assertGreater(timeout.sock_read, 380)
        self.assertLessEqual(timeout.sock_read, timeout.total)

    async def test_selected_group_never_falls_back(self):
        self.api.client.post.return_value = Mock(status=429)
        with self.assertRaises(InferenceError) as result:
            await self.api.upstream(self.body)
        self.assertEqual(result.exception.status,429)
        self.api.client.post.assert_awaited_once()

    async def test_retired_routes_rejected_before_dispatch(self):
        for speed in ("xslow", "slow", "fast", "xfast"):
            body = {**self.body, "model": "qwen4-" + speed}
            with self.assertRaises(InferenceError) as result:
                normalize(body, GROUPS)
            self.assertEqual(result.exception.status, 404)
            with self.assertRaises(InferenceError):
                await self.api.upstream(body)
        self.api.client.post.assert_not_awaited()
