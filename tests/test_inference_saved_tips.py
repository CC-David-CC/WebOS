import asyncio
import json
import unittest
from contextlib import AsyncExitStack
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from webos_inference import InferenceAPI
from webos_inference.tips import queues, saved_tip


class QueueVisibilityTest(unittest.IsolatedAsyncioTestCase):
    async def test_only_the_owner_sees_its_pending_request_and_chat(self):
        job, thread, turn, tip = (uuid4() for _ in range(4))
        waiting = dict(owner="first", tip=str(tip), tier="qwen4-llm-49-gpu", state="waiting", thread=thread, turn=turn)
        service = SimpleNamespace(
            key=AsyncMock(return_value={"owner": "first"}),
            tip_waiters={job: waiting, uuid4(): dict(waiting, owner="second")},
        )
        response = await InferenceAPI.tip_queue(service, None)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(json.loads(response.text)["requests"], [
            dict(request=str(job), tip=str(tip), tier=waiting["tier"], state="waiting", thread=str(thread), turn=str(turn))
        ])


class SavedTipTest(unittest.TestCase):
    def setUp(self):
        self.user = str(uuid4())
        self.tip = str(uuid4())
        self.seed = {"model": "qwen4-fast", "messages": [
            {"role": "developer", "content": "Project instructions."},
            {"role": "user", "content": f"QCodex saved tip v1 {self.tip}\nEvidence"}]}
        self.side = deepcopy(self.seed)
        self.side["messages"].extend([
            {"role": "assistant", "content": "Ready."},
            {"role": "developer", "content": "<side_conversation>"},
            {"role": "user", "content": "Side conversation boundary.\nOnly use the saved turn."},
            {"role": "user", "content": "Question"}])

    def test_siblings_match_seed_and_are_bound_to_owner_and_model(self):
        save = saved_tip(self.seed, self.user)[1]
        use = saved_tip(self.side, self.user)[1]
        self.assertEqual(save.replace(".save.", ".use."), use)
        self.side["messages"][-1]["content"] = "A different question"
        self.assertEqual(saved_tip(self.side, self.user)[1], use)
        self.assertNotEqual(saved_tip(self.side, str(uuid4()))[1], use)
        self.assertNotEqual(saved_tip(dict(self.side, model="qwen4-xfast"), self.user)[1], use)
        self.assertNotEqual(saved_tip(dict(self.side, tools=[{"type": "function"}]), self.user)[1], use)
        self.side["messages"][0]["content"] = "Revised instructions."
        self.assertNotEqual(saved_tip(self.side, self.user)[1], use)

    def test_ordinary_follow_up_and_unenrolled_chat(self):
        ordinary = deepcopy(self.side)
        del ordinary["messages"][3:5]
        self.assertIsNone(saved_tip(ordinary, self.user))
        self.assertIsNone(saved_tip(dict(self.seed, model="qwen4-slow"), self.user))
        for message in ["hello", f"quoted: QCodex saved tip v1 {self.tip}\n", "QCodex saved tip v1 broken\n"]:
            self.seed["messages"][-1]["content"] = message
            self.assertIsNone(saved_tip(self.seed, self.user))

    def test_first_regular_fork_uses_the_matching_named_parent(self):
        fork = deepcopy(self.seed)
        fork["messages"].extend([
            {"role": "assistant", "content": "READY"},
            {"role": "developer", "content": "Current working directory changed."},
            {"role": "user", "content": "First question."},
        ])
        saved = saved_tip(self.seed, self.user)[1]
        used = saved_tip(fork, self.user, fork_parent=self.tip)
        self.assertEqual(used, (self.tip, saved.replace(".save.", ".use.")))
        self.assertIsNone(saved_tip(fork, self.user))
        self.assertIsNone(saved_tip(fork, self.user, fork_parent=uuid4()))
        self.assertNotEqual(saved_tip(fork, str(uuid4()), fork_parent=self.tip), used)
        changed = deepcopy(fork)
        changed["messages"][0]["content"] = "Another set of project instructions."
        self.assertNotEqual(saved_tip(changed, self.user, fork_parent=self.tip), used)
        fork["messages"].extend([
            {"role": "assistant", "content": "First answer."},
            {"role": "user", "content": "Continue."},
        ])
        self.assertIsNone(saved_tip(fork, self.user, fork_parent=self.tip))


class WorkerGroupQueues(unittest.IsolatedAsyncioTestCase):
    async def test_independent_groups_and_waiter_cancellation(self):
        cpu, gpu, single = "qwen4-r730-cpu", "qwen4-r730-gpu", "qwen4-llm-49-gpu"
        groups = {cpu: {"tier": "qwen4-xslow", "deployments": list("abcd")},
                  gpu: {"tier": "qwen4-xslow", "deployments": list("efg")},
                  single: {"tier": "qwen4-fast", "deployments": ["h"]}}
        slots = queues(["qwen4-xslow", "qwen4-fast"], groups)
        self.assertIs(slots[single], slots["qwen4-fast"])
        seed = {"model": "qwen4-xslow", "messages": [
            {"role": "user", "content": f"QCodex saved tip v1 {uuid4()}\nInventory"}]}
        self.assertIsNotNone(saved_tip(seed, str(uuid4()), slots))
        order = []
        async def wait(label):
            async with slots[gpu]:
                order.append(label)
        async with AsyncExitStack() as held:
            for _ in range(3):
                await held.enter_async_context(slots[gpu])
            self.assertTrue(slots[gpu].locked())
            for _ in range(4):
                self.assertFalse(slots[cpu].locked())
                await held.enter_async_context(slots[cpu])
            self.assertTrue(slots[cpu].locked())
            waiters = [asyncio.create_task(wait(i)) for i in range(3)]
            await asyncio.sleep(0)
            waiters[1].cancel()
            with self.assertRaises(asyncio.CancelledError):
                await waiters[1]
        await asyncio.wait_for(asyncio.gather(waiters[0], waiters[2]), timeout=1)
        self.assertEqual(order, [0, 2])
