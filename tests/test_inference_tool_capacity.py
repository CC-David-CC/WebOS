"""Definition limits are independent of generated calls and streaming indices."""

import unittest

from webos_inference import normalize
from webos_inference.chat_tools import collect_calls, tool_call_ids, tool_options
from webos_inference.store import InferenceError


def definition(index):
    return {
        "type": "function",
        "function": {
            "name": f"mcp__app{index // 10:03d}__action{index % 10}",
            "parameters": {"type": "object", "properties": {}},
        },
    }


def action(index):
    return {
        "type": "function",
        "id": f"call_{index}",
        "function": {"name": definition(index)["function"]["name"], "arguments": "{}"},
    }


class ToolCapacity(unittest.TestCase):
    def test_one_hundred_namespaces_with_repeated_short_names(self):
        tools = [definition(i) for i in range(1000)]
        body = {
            "model": "qwen4-xfast",
            "messages": [{"role": "user", "content": "Use the last app."}],
            "tools": tools,
            "stream": True,
            "tool_choice": {"type": "function", "function": {"name": "mcp__app099__action9"}},
        }
        payload, _ = normalize(body, (body["model"],))
        self.assertEqual(payload["tools"], tools)
        self.assertEqual(payload["tool_choice"], body["tool_choice"])

    def test_preserve_all_definitions_at_capacity(self):
        for count in (0, 1, 127, 128, 129, 249, 1023, 1024):
            with self.subTest(count=count):
                tools = [definition(i) for i in range(count)]
                tool_options({"tools": tools})
                self.assertEqual(tools, [definition(i) for i in range(count)])

    def test_excess_declarations_are_refused_instead_of_truncated(self):
        items = [definition(i) for i in range(1025)]
        with self.assertRaisesRegex(InferenceError, "1024 function definitions") as caught:
            tool_options({"tools": items})
        self.assertEqual(caught.exception.status, 400)
        self.assertEqual(len(items), 1025)

    def test_validation_reaches_end_of_large_menu(self):
        items = [definition(i) for i in range(1023)]
        for bad in (definition(0), {"type": "function", "function": {"name": "!"}},
                    {"type": "function", "function": {"name": "x" * 65}},
                    {"type": "function", "function": {"name": "a", "parameters": []}},
                    {"type": "namespace", "name": "x", "tools": []}):
            with self.subTest(bad=bad), self.assertRaises(InferenceError):
                tool_options({"tools": [*items, bad]})

    def test_unknown_choice_still_refused(self):
        with self.assertRaises(InferenceError):
            tool_options({"tools": [definition(i) for i in range(1024)],
                          "tool_choice": {"type": "function", "function": {"name": "mcp__other__action0"}}})

    def test_call_batch_limit_does_not_grow_with_catalog(self):
        self.assertEqual(len(tool_call_ids([action(i) for i in range(128)])), 128)
        with self.assertRaises(InferenceError):
            tool_call_ids([action(i) for i in range(129)])

    def test_stream_index_limit_does_not_grow_with_catalog(self):
        calls = {}
        collect_calls(calls, [dict(action(999), index=127)])
        self.assertEqual(calls[127]["function"]["name"], "mcp__app099__action9")
        for index in (-1, 128, 1023, True):
            with self.subTest(index=index), self.assertRaises(ValueError):
                collect_calls(calls, [dict(action(0), index=index)])
        self.assertEqual(set(calls), {127})


if __name__ == "__main__":
    unittest.main()
