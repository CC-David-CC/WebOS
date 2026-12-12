import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from webos_inference import InferenceError, metering, transfers


class TransferContract(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.key = dict(owner="account", id=uuid4())
        self.api = SimpleNamespace(store=None, transfer_profiles={"worker": "cuda"},
            transfer_owners=set(), planning=set(), pending=set(), active_copies=set(),
            meter=SimpleNamespace(dispatch_key=b"v"*32))
        self.thread = uuid4()
        self.job = uuid4()
        self.expires = int(time.time())+120
        self.offer = dict(target="worker", thread=str(self.thread), job=str(self.job), transfer_cc=12)
        self.plan = dict(self.offer, sha="a"*64, descriptor=dict(version="1-2-3-4"))
        self.order = dict(target="worker", thread=str(self.thread), action="copy", job=str(self.job),
                          expires=self.expires, max_cc=12,
                          quote=transfers.signed_quote(self.api,self.key,self.plan,self.expires))

    async def test_plan_owner_key_price_version_and_deadline_are_bound(self):
        with patch.object(transfers,"lookup",return_value=None), patch.object(
                transfers,"execute",AsyncMock(return_value="ok")) as run, patch.object(
                transfers,"describe",AsyncMock(return_value=(self.offer,self.plan))) as describe:
            for key, order in [(dict(self.key,owner="other"),self.order),
                               (dict(self.key,id=uuid4()),self.order),
                               (self.key,dict(self.order,expires=int(time.time())-1)),
                               (self.key,dict(self.order,max_cc=True)),
                               (self.key,dict(self.order,max_cc=11)),
                               (self.key,dict(self.order,extra="ignored"))]:
                with self.assertRaises(InferenceError):
                    await transfers.command(self.api,key,self.thread,order)
            with patch.dict(self.plan,descriptor=dict(version="1-2-4-4")):
                with self.assertRaises(InferenceError):
                    await transfers.command(self.api,self.key,self.thread,self.order)
            run.assert_not_awaited()
            self.assertEqual(await transfers.command(self.api,self.key,self.thread,self.order),"ok")
            run.assert_awaited_once()
            self.api.transfer_owners={"somebody else"}
            describe.reset_mock()
            with self.assertRaises(InferenceError):
                await transfers.command(self.api,self.key,self.thread,self.order)
            describe.assert_not_awaited()

    async def test_no_transmission_on_duplicate_or_receipt_lookup(self):
        row=dict(job=self.job, thread=self.thread, turn=uuid4(), status="posted", tokens=10,
                 target_host="worker",source_host="source",proof=self.order["quote"],cc=12,
                 payload_bytes=12<<20)
        with patch.object(transfers,"lookup",return_value=row), patch.object(
                transfers,"execute",AsyncMock()) as run:
            first=await transfers.command(self.api,self.key,self.thread,self.order)
            second=await transfers.command(self.api,self.key,self.thread,
                dict(thread=str(self.thread),job=str(self.job),action="copy-status"))
            self.assertEqual(first,second)
            self.assertEqual(first["charged_cc"],12)
            run.assert_not_awaited()

    async def test_unreachable_cannot_release_or_post(self):
        row=dict(owner="u",thread=self.thread,job=self.job,payload_bytes=100,tokens=5,
                 receiver="reader",profile="cuda",checkpoint_sha=b"a"*32)
        self.api.meter= metering.Metering("rate",b"z"*32,{"reader":("worker",b"w"*32)})
        with patch.object(transfers,"control",AsyncMock(side_effect=transfers.unavailable())), patch.object(
                transfers,"settle") as settle:
            with self.assertRaises(InferenceError):
                await transfers.resolve(self.api,row)
            settle.assert_not_called()
        for invalid in [{}, {"accepted":1}, {"accepted":True,"version":"1-2-3-99"},
                        {"accepted":False, "version":"1-2-3-100"}]:
            with self.assertRaises(InferenceError):
                transfers.settle(None,row,invalid)
