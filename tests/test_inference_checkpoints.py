import unittest
from multidict import CIMultiDict
from webos_inference import checkpoints, normalize, InferenceAPI
from webos_inference.store import InferenceError


class CheckpointTest(unittest.TestCase):
    def setUp(self):
        self.gpu = "qwen4-llm-60-gpu"
        self.cpu = "qwen4-llm-60-cpu"
        self.data = normalize(dict(model=self.gpu, temperature=0, max_tokens=16,
                                   messages=[dict(role="user", content="Short test")]), {self.gpu})[0]

    def test_owner_host_operation_and_request(self):
        def key(owner, op, **changes):
            return checkpoints.scope(b"z"*32, owner, op, dict(self.data, **changes)).split(".")
        base = key("sam", "record")
        cpu = key("sam", "continue", model=self.cpu)
        self.assertEqual(base[2], cpu[2])
        self.assertNotEqual(base[3], cpu[3])
        self.assertNotEqual(base[2], key("sam", "record", model="qwen4-llm-49-gpu")[2])
        self.assertNotEqual(base[2], key("pat", "record")[2])
        self.assertNotEqual(base[3], key("sam", "record", max_tokens=17)[3])
        self.assertNotEqual(base[3], key("sam", "record", messages=[dict(role="user", content="Other")])[3])
        self.assertNotEqual(base, key("sam", "continue"))
        for op, change in [("record", dict(model=self.cpu)), ("prepare", {}), ("record",dict(stream=True)),
                           ("continue",dict(prompt_cache_key="private")), ("continue",dict(temperature=1)),
                           ("record",dict(max_tokens=1025))]:
            with self.assertRaises(InferenceError):
                key("sam", op, **change)

    def test_proxy_can_omit_false_stream_only(self):
        payload = dict(self.data, stream=False)
        expected = checkpoints.scope(b"z"*32, "sam", "record", payload)
        del payload["stream"]
        self.assertEqual(expected, checkpoints.scope(b"z"*32, "sam", "record", payload))
        with self.assertRaises(InferenceError):
            checkpoints.scope(b"z"*32, "sam", "record", dict(payload, stream=True))

    def test_enrollment(self):
        h = CIMultiDict()
        self.assertIsNone(checkpoints.action_for(h))
        h.add(checkpoints.HEADER, "record")
        self.assertEqual(checkpoints.action_for(h), "record")
        h.add(checkpoints.HEADER, "record")
        with self.assertRaises(InferenceError):
            checkpoints.action_for(h)
        with self.assertRaises(ValueError):
            InferenceAPI(None, "http://unused", "private", {self.gpu:dict(deployments=["x"],checkpoints=True)})

    def test_preparation_budget(self):
        name = "X-WebOS-Prepare-Max-CC"
        self.assertEqual(checkpoints.budget(CIMultiDict({name:"2034"}), "prepare"), 2034)
        for value in ("0", "01", "2400001", "3.5", "-1", "x", "١"):
            with self.assertRaises(InferenceError):
                checkpoints.budget(CIMultiDict({name:value}), "prepare")
        for headers, action in [([], "prepare"), ([(name,"23"),(name,"23")], "prepare"),
                                ([(name,"23")],"record"), ([(name,"23")],None)]:
            with self.assertRaises(InferenceError):
                checkpoints.budget(CIMultiDict(headers), action)
