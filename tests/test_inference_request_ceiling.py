from contextlib import contextmanager
import unittest
from webos_inference import metering


class Store:
    def __init__(self):
        self.calls = []
        self.grant = False

    @contextmanager
    def transaction(self):
        try:
            yield
        except Exception:
            self.grant = False
            raise

    def execute(self, sql, values):
        self.calls.append(sql)
        if "reserve_meter" in sql:
            self.grant = True
        return self

    def __iter__(self):
        return iter([{"worker_group": "group"}])

    def fetchone(self):
        return {"ceiling": 99}


class RequestCeiling(unittest.TestCase):
    def test_strict(self):
        self.assertIsNone(metering.request_ceiling({}, set()))
        for limit in (True, 0, None, "99", 2400001, 1.9):
            with self.assertRaises(metering.InferenceError):
                metering.request_ceiling({"model": "g", "webos_max_cc": limit}, {"g"})
        with self.assertRaises(metering.InferenceError):
            metering.request_ceiling({"model": "g", "webos_max_cc": 99}, set())
        self.assertEqual(
            metering.request_ceiling({"model": "g", "webos_max_cc": 99}, {"g"}), 99
        )

    def test_grant_is_atomic(self):
        for limit, granted in ((None, True), (100, True), (99, True), (98, False)):
            store = Store()
            reply = metering.Metering.authorize(
                store,
                dict(id="id", status="running", owner="owner"),
                dict(
                    max_output=8,
                    terminal=None,
                    execution=None,
                    tariff="tariff",
                    client_ceiling=limit,
                ),
                "group",
                "slot",
                "execution",
                dict(inputs=12, outputs=5),
            )
            self.assertEqual(reply["granted"], granted)
            self.assertEqual(store.grant, granted)
            self.assertEqual(any("worker_slot=" in c for c in store.calls), granted)


class EndToEndRequest(unittest.IsolatedAsyncioTestCase):
    async def test_ceiling_kept_out_of_model_payload(self):
        import json
        from types import SimpleNamespace
        from unittest.mock import AsyncMock, patch
        import webos_inference as api

        class Content:
            async def iter_chunked(self, size):
                yield json.dumps(
                    {"model": "qwen4-test-gpu", "webos_max_cc": 1}
                ).encode()

        request = SimpleNamespace(
            content_type="application/json",
            headers={},
            content=Content(),
            content_length=None,
        )
        stub = SimpleNamespace(
            key=AsyncMock(), metered_models={"qwen4-test-gpu"}, worker_groups={}
        )
        with patch.object(
            api, "normalize", side_effect=RuntimeError("stop")
        ) as checked:
            with self.assertRaisesRegex(RuntimeError, "stop"):
                await api.InferenceAPI.chat(stub, request)
            checked.assert_called_once_with({"model": "qwen4-test-gpu"}, {})


class PreparationCapacity(unittest.IsolatedAsyncioTestCase):
    async def test_check_before_paid_work(self):
        from unittest.mock import AsyncMock, patch
        from webos_inference import prefix

        base = dict(
            source_host="gpu",
            key_id=1,
            source_slot="s",
            tokens=50,
            payload_bytes=300,
            receiver="r",
        )
        item = dict(automatic=dict(tokens=50, bytes=300, version="v"))
        with (
            patch.object(prefix, "permitted"),
            patch.object(prefix.moves, "available", AsyncMock(return_value=base)),
            patch.object(prefix.cache, "contact", AsyncMock(return_value=item)),
            patch.object(prefix.moves, "receipt_plan", return_value={"scope": "keep"}),
            patch.object(
                prefix.moves, "control", AsyncMock(return_value={"fits": False})
            ) as control,
        ):
            with self.assertRaises(metering.InferenceError):
                await prefix.snapshot(
                    None, {"owner": "a", "id": 1}, "parent", "anchor", "gpu", "cpu"
                )
            _, reader, operation, plan = control.await_args.args
            self.assertEqual(
                (reader, operation, plan["scope"]), ("r", "capacity", "keep")
            )
            self.assertEqual(plan["bytes"], plan["delta"]["full"])
