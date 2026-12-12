import unittest

from webos_inference import MAX_OUTPUT, normalize
from webos_inference.store import InferenceError


class OutputLimitTest(unittest.TestCase):
    def normalize(self, **fields):
        alias = "qwen4-llm-49-gpu"
        body = {"model": alias, "messages": [{"role": "user", "content": "hi"}], **fields}
        return normalize(body, (alias,))[0]

    def test_default_omits_output_limit(self):
        for stream in (False, True):
            for effort in ("off", "high"):
                request = self.normalize(stream=stream, reasoning_effort=effort)
                self.assertNotIn("max_tokens", request)
                self.assertNotIn("max_completion_tokens", request)

    def test_explicit_limit(self):
        for field in ("max_tokens", "max_completion_tokens"):
            for limit in (1, MAX_OUTPUT):
                request = self.normalize(**{field: limit})
                self.assertEqual(request["max_tokens"], limit)
                self.assertNotIn("max_completion_tokens", request)
            for invalid in (None, True, 0, -1, MAX_OUTPUT + 1, "4096"):
                with self.subTest(field=field, invalid=invalid), self.assertRaises(InferenceError):
                    self.normalize(**{field: invalid})
        with self.assertRaises(InferenceError):
            self.normalize(max_tokens=1, max_completion_tokens=1)
