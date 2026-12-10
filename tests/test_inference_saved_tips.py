import unittest
from copy import deepcopy
from uuid import uuid4

from webos_inference.tips import saved_tip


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
