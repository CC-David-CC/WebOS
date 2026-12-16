import json
from io import BytesIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from webos_compute import ai_chat


class SamplingTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch('webos_compute.chat_router.catalog', return_value={
            'base': 'http://127.0.0.1:28149/v1', 'models': [ai_chat.MODEL,'qwen4-test-gpu'],
            'auto': {'qwen4-test-gpu': 28149}}))
        self.enterContext(patch('webos_compute.chat_router.healthy', return_value='qwen4-test-gpu'))
        self.turn = {'model': ai_chat.MODEL, 'messages': [{'role': 'user', 'content': 'Hello'}]}

    def worker_request(self, **overrides):
        queued = ai_chat.normalize({**self.turn, **overrides})
        reply = BytesIO(b'{"choices":[{"message":{"content":"hello"}}]}')
        with patch.object(ai_chat, 'urlopen', return_value=reply) as worker:
            ai_chat.render(json.loads(json.dumps(queued)))
        return json.loads(worker.call_args.args[0].data)

    def test_default_worker_profile(self):
        req = self.worker_request()
        self.assertEqual((req['temperature'], req['top_p'], req['top_k'], req['min_p'],
                          req['presence_penalty'], req['frequency_penalty'], req['repetition_penalty']),
                         (0.7, 0.8, 20, 0, 1.5, 0, 1))
        self.assertEqual(req['reasoning_effort'], 'none')

    def test_overrides_survive_admission_and_render(self):
        req = self.worker_request(temperature=0, top_p=1, presence_penalty=0,
                                  frequency_penalty=0.6, max_completion_tokens=8,
                                  stop=['done'], reasoning_effort='high')
        self.assertEqual((req['temperature'], req['top_p'], req['presence_penalty'],
                          req['frequency_penalty'], req['max_tokens'], req['stop'],
                          req['reasoning_effort']), (0, 1, 0, 0.6, 8, ['done'], 'none'))

    def test_invalid_controls_are_rejected_before_queueing(self):
        for key, value in [('temperature', False), ('top_p', float('nan')), ('presence_penalty', 3),
                           ('max_tokens', -1), ('stop', [9])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                ai_chat.normalize({**self.turn, key: value})
