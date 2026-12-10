import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from webos_inference.metering import Metering, sign


class IncompleteWorkerEvidence(unittest.TestCase):
    def setUp(self):
        self.job, self.execution = uuid4(), uuid4()
        self.secret = b"s" * 32
        self.meter = Metering("example", b"d" * 32, {"cpu1": ("local-cpu", self.secret)})
        self.store = MagicMock()
        self.db = self.store.transaction.return_value.__enter__.return_value
        order = {"worker_group": "local-cpu", "worker_slot": "cpu1", "execution": self.execution}
        self.enterContext(patch.object(self.meter, "lock", return_value=({}, order)))
        self.reconcile = self.enterContext(patch.object(self.meter, "reconcile"))
        self.body = dict(request=str(self.job), execution=str(self.execution), slot="cpu1",
                         native_instance="example-process", native_request="completion-1",
                         single_leg=True, outcome="interrupted",
                         counters=dict(resident=6,host_ram=0,local_disk=0,evaluated=3,accepted=1,unknown=0))

    def verify_review(self, body):
        signed = sign(self.secret, "receipt", body)
        result = self.meter.event(self.store, "receipt", body, signed)
        self.assertEqual(result, {"acknowledged": True, "review": "unclassified"})
        self.reconcile.assert_not_called()
        self.db.execute.assert_called_once()
        statement, params = self.db.execute.call_args.args
        self.assertIn("INSERT INTO meter_diagnostic", statement)
        self.assertEqual(params[0], self.job)
        self.assertEqual(params[3], bytes.fromhex(signed))
        return params[-1].obj

    def test_periodic_checkpoint_has_no_terminal_count(self):
        body = dict(self.body, final_counts=False)
        saved = self.verify_review(body)
        self.assertIs(saved["final_counts"], False)
        self.assertEqual(saved["counters"], body["counters"])
        self.assertEqual(saved["native_request"], body["native_request"])

    def test_nonzero_usage_requires_native_request(self):
        self.verify_review(dict(self.body, native_request=None))

    def test_nonzero_usage_requires_worker_instance(self):
        self.verify_review(dict(self.body, native_instance=""))
