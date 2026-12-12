import unittest

from webos_inference import normalize
from webos_inference.store import InferenceError


MODEL = "qwen4-llm-60-gpu"


class ReasoningHistoryTest(unittest.TestCase):
    def test_assistant_reasoning_survives_a_new_user_message(self):
        thinking = {"role": "assistant", "content": None, "reasoning_content": "Inspect the screenshot."}
        messages = [
            {"role": "user", "content": "Take a screenshot."},
            thinking,
            {"role": "user", "content": "What do you see?"},
        ]
        body, _ = normalize({"model": MODEL, "messages": messages}, (MODEL,))
        self.assertEqual(body["messages"], [messages[0], {**thinking, "content": ""}, messages[2]])
        self.assertIsNone(thinking["content"])

    def test_null_content_still_requires_reasoning_or_tool_calls(self):
        for message in (
            {"role": "user", "content": None},
            {"role": "assistant", "content": None},
            {"role": "assistant", "content": None, "reasoning_content": ""},
            {"role": "assistant", "content": None, "reasoning_content": None},
        ):
            with self.subTest(message=message), self.assertRaisesRegex(InferenceError, "Expected a text string"):
                normalize({"model": MODEL, "messages": [message]}, (MODEL,))
