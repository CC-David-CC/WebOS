import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4, uuid5

from webos_inference import InferenceError, prefix, transfers, fleet_jobs


class PrefixContract(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.parent, self.turn, self.prep = uuid4(), uuid4(), uuid4()
        self.job = uuid5(self.prep, "pcc-side-v1")
        self.gpu, self.cpu = "qwen4-a-gpu", "qwen4-b-cpu"
        self.key = {"owner": "test", "id": uuid4()}
        self.api = SimpleNamespace(
            store=None,
            transfer_owners={"test"},
            worker_groups={self.cpu: {"deployments": ["r"]}},
            transfer_profiles={self.cpu: "cuda"},
            require_enabled=lambda name: None,
        )
        self.base = dict(
            job=uuid4(),
            status="posted",
            retired=False,
            delta=None,
            source_host=self.gpu,
            target_host=self.cpu,
            source_slot="s",
            turn=self.turn,
            tokens=20,
        )
        self.s = dict(
            mode="prepare",
            base_job=str(self.base["job"]),
            destination=self.cpu,
            question=0,
            base=20,
            shared=7,
            size=280,
            full=300,
            sha="a" * 64,
            prefix="b" * 64,
        )
        self.row = dict(
            side=self.s,
            target=self.gpu,
            worker_slot="s",
            anchor=self.turn,
            accepted=0,
            reused=20,
            evaluated=7,
        )

    def test_route_is_opt_in_and_account_scoped(self):
        with patch.dict(os.environ, WEBOS_INFERENCE_GPU_PREFIX=""):
            with self.assertRaises(InferenceError):
                prefix.permitted(self.api, self.key, self.gpu, self.cpu)
        with patch.dict(
            os.environ, WEBOS_INFERENCE_GPU_PREFIX=self.gpu + "/" + self.cpu
        ):
            prefix.permitted(self.api, self.key, self.gpu, self.cpu)
            with self.assertRaises(InferenceError):
                prefix.permitted(
                    self.api, dict(self.key, owner="other"), self.gpu, self.cpu
                )

    def test_require_exact_parent_and_signed_counts(self):
        prefix.validate(self.row, self.base)
        for change in (
            {"turn": uuid4()},
            {"source_slot": "changed"},
            {"tokens": 21},
            {"delta": {"nested": True}},
            {"status": "held"},
            {"retired": True},
        ):
            with self.assertRaises(InferenceError):
                prefix.validate(self.row, dict(self.base, **change))
        for change in (
            {"reused": 19},
            {"evaluated": 8},
            {"accepted": 1},
            {"side": dict(self.s, question=1)},
            {"side": dict(self.s, full=280)},
        ):
            with self.assertRaises(InferenceError):
                prefix.validate(dict(self.row, **change), self.base)

    async def test_ready_prefix_never_becomes_default_parent(self):
        delta = dict(self.base, delta={"full": 300})
        with (
            patch.object(transfers, "entries", return_value=[delta, self.base]),
            patch.object(
                transfers, "present", AsyncMock(return_value={"present": True})
            ) as probe,
        ):
            ready = await transfers.available(
                self.api, "test", self.parent, self.turn, self.cpu
            )
            self.assertIs(ready, self.base)
            probe.assert_awaited_once_with(self.api, self.base)

    async def test_retry_recovers_original_move_without_export(self):
        row = dict(
            self.base,
            thread=self.parent,
            job=self.job,
            payload_bytes=280,
            cc=1,
            delta=dict(prep=str(self.prep), prefix="b" * 64, full=300),
        )
        with (
            patch.object(transfers, "lookup", return_value=row),
            patch.object(transfers, "execute", AsyncMock()) as start,
        ):
            receipt = await prefix.deliver(
                self.api, self.key, self.parent, self.prep, self.job, 1
            )
            self.assertEqual(receipt["charged_cc"], 1)
            self.assertEqual(receipt["full_bytes"], 300)
            self.assertEqual(receipt["payload_bytes"], 280)
            for job, limit in [(uuid4(), 1), (self.job, 0), (self.job, True)]:
                with self.assertRaises(InferenceError):
                    await prefix.deliver(
                        self.api, self.key, self.parent, self.prep, job, limit
                    )
            start.assert_not_awaited()

    async def test_no_silent_fallback_when_preparation_id_missing(self):
        data = dict(
            action="begin-job",
            kind="cpu",
            turn=str(self.turn),
            target=self.cpu,
            thread=str(self.parent),
            job=str(uuid4()),
            prepared=None,
        )
        with patch.object(fleet_jobs, "start", AsyncMock()) as start:
            with self.assertRaises(InferenceError):
                await fleet_jobs.command(self.api, self.key, data)
            start.assert_not_awaited()
