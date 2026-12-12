import hashlib
import unittest
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from webos_inference import InferenceAPI, InferenceError, continuations, metering, normalize

CPU, GPU = "qwen4-example-cpu", "qwen4-example-gpu"


class ContinuationTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        groups = {
            GPU: dict(deployments=["g0", "g1"], cache_ports=[30101, 30102]),
            CPU: dict(deployments=["c0", "c1"], cpu_ports=[30103, 30104]),
        }
        meter = metering.Metering("test", b"t"*32, {
            slot: (name, b"w"*32) for name, g in groups.items() for slot in g["deployments"]
        })
        self.api = InferenceAPI(None, "http://localhost", "local", groups, meter=meter, metered_models=groups)
        self.api.client = AsyncMock()
        self.parent, self.thread = uuid4(), uuid4()
        self.body, _ = normalize(dict(model=CPU, messages=[dict(role="user", content="hi")]), groups)

    async def prepare(self, thread, tip=None):
        await continuations.prepare(self.api, "owner", thread, self.parent, tip, self.body)

    async def test_bound_to_parent_slot_account_and_exact_request(self):
        with patch("webos_inference.cache.contact", AsyncMock(side_effect=[{}, {"automatic": {"tokens": 20}}])):
            await self.prepare(self.thread)
        key = self.body.pop("prompt_cache_key")
        scope = self.api.meter.cache_scope("owner", self.parent, "g1")
        self.assertNotEqual(scope, self.api.meter.cache_scope("other", self.parent, "g1"))
        digest = hashlib.sha256(metering.encode(self.body)).hexdigest()
        self.assertEqual(key, f"pcc-read-v1.{scope}.automatic.{digest}")
        self.assertEqual(self.body["max_tokens"], 128)

    async def test_no_cold_or_unmetered_fallback(self):
        with patch("webos_inference.cache.contact", AsyncMock(return_value={})):
            for thread in (None, self.thread):
                with self.assertRaises(InferenceError) as error:
                    await self.prepare(thread)
                self.assertEqual(error.exception.status, 409)
        self.api.client.post.assert_not_awaited()

    async def test_named_source(self):
        tip = str(uuid4())
        with patch("webos_inference.cache.contact", AsyncMock(side_effect=[{"named":{"tokens":8}}, {}])):
            await self.prepare(self.thread, (tip, "pcc-tip-v1.use.key"))
        key = self.body["prompt_cache_key"]
        self.assertIn(self.api.meter.cache_scope("owner", tip, "g0") + ".named.", key)

    async def test_auth_and_physical_placement(self):
        self.api.cpu_busy.add("c0")
        self.api.client.post.return_value = Mock(status=200, headers={"x-pcc-slot":"c1"})
        self.assertEqual((await self.api.upstream(self.body))[1], CPU)
        call = self.api.client.post.await_args
        self.assertEqual(call.args[0], "http://127.0.0.1:30104/v1/chat/completions")
        self.assertEqual(call.kwargs["headers"]["Authorization"],
                         "Bearer " + metering.sign(b"w"*32, "cpu-http-v1", "c1"))
        self.api.client.post.return_value = Mock(status=200, headers={"x-pcc-slot":"c0"})
        with self.assertRaises(InferenceError):
            await self.api.upstream(self.body)
        self.assertEqual(self.api.cpu_busy, {"c0"})

    async def test_streamed_cpu_is_not_redispatched(self):
        self.api.client.post.return_value = Mock(status=409, headers={"x-pcc-slot":"c0"})
        with self.assertRaises(InferenceError) as error:
            await self.api.upstream(dict(self.body, stream=True), pinned=True)
        self.assertEqual(error.exception.status, 409)
        self.api.client.post.assert_awaited_once()

    async def test_affinity_then_idle_rotation(self):
        async def send(tag, expected):
            self.api.client.post.return_value = Mock(status=200, headers={"x-pcc-slot": expected})
            payload = dict(self.body, prompt_cache_key="bound.pcc-read-v1." + tag*64 + ".automatic.sig")
            await self.api.upstream(payload)

        await send("a", "c0")
        await send("a", "c0")
        await send("b", "c1")
        await send("c", "c0")
        await send("b", "c1")
