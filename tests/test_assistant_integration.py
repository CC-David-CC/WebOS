"""Integration checks require an isolated application database and private worker."""
from types import SimpleNamespace
import os
import time
import unittest
import uuid

from webos_compute.assistant import Assistant
from webos_compute.retrieval import Retrieval, Source, Changed, cited_answer

SERVICE = os.getenv('TEST_CHAT_FILES_SERVICE')


@unittest.skipUnless(SERVICE, 'requires disposable assistant schema')
class AccountTests(unittest.TestCase):
    def test_browser_grant_precedence_and_revocation(self):
        subject, other, thread = (str(uuid.uuid4()) for _ in range(3))
        tools = Assistant(SERVICE).tools
        initial = tools(subject, 'open-webui', thread)
        self.assertFalse(initial['calculator'] or initial['applications'])
        allowed = tools(subject, 'open-webui', 'default', dict(initial, calculator=True))
        self.assertEqual(tools(subject, 'open-webui', thread), allowed)
        self.assertEqual(tools(subject, 'ai-chat', thread), initial)
        self.assertEqual(tools(other, 'open-webui', thread), initial)
        revoked = tools(subject, 'open-webui', thread, dict(allowed, calculator=False))
        self.assertNotEqual(allowed['revision'], revoked['revision'])
        with self.assertRaises(ValueError):
            tools(subject, 'open-webui', thread, allowed)
        self.assertEqual(tools(subject, 'open-webui', thread), revoked)
        self.assertEqual(tools(subject, 'open-webui', 'default'), allowed)

    def test_shared_preferences(self):
        assistant = Assistant(SERVICE)
        a, b = [SimpleNamespace(kind='registered', sub=str(uuid.uuid4())) for _ in range(2)]
        def save(operation, **kwargs):
            revision = assistant.read(a.sub)['revision']
            return assistant.dispatch(a, dict(operation='assistant-'+operation, revision=revision, **kwargs))
        save('profile', name='Finch', instructions='Use metric units')
        with self.assertRaises(ValueError):
            save('remember', text='Scale 1:100')
        save('remember', text='Scale 1:100', confirmed=True)
        save('skill', name='/brief', text='Three bullet points')
        with self.assertRaises(ValueError):
            save('skill', name='/BRIEF', text='overwrite')
        with self.assertRaises(ValueError):
            assistant.dispatch(a, dict(operation='assistant-profile', revision=0, name='', instructions=''))
        context = assistant.context(a.sub, '/brief road plan')
        for phrase in ('Finch', 'metric', '1:100', 'Three bullet points'):
            self.assertIn(phrase, context)
        self.assertEqual(assistant.context(b.sub, '/brief'), '')
        self.assertNotIn('Three bullet points', assistant.context(a.sub, 'Explain /brief'))
        save('forget', index=0)
        self.assertNotIn('1:100', assistant.context(a.sub, '/brief'))
        thread = str(uuid.uuid4())
        assistant.options(a.sub, 'ai-chat', 'default', dict(preferences=False, search=True))
        self.assertFalse(assistant.options(a.sub, 'ai-chat', thread)['preferences'])
        assistant.options(a.sub, 'ai-chat', thread, dict(preferences=True, search=False))
        self.assertTrue(assistant.options(a.sub, 'ai-chat', thread)['preferences'])
        self.assertTrue(assistant.options(a.sub, 'open-webui', thread)['search'])
        self.assertFalse(assistant.options(a.sub, 'ai-chat', thread)['search'])
        self.assertTrue(assistant.options(b.sub, 'ai-chat', thread)['search'])


@unittest.skipUnless(SERVICE and os.getenv('TEST_OPENVIKING') == '1', 'requires real local OpenViking')
class RetrievalTests(unittest.TestCase):
    def test_isolation_and_revocation(self):
        worker = Retrieval(SERVICE)
        a,b,thread = (str(uuid.uuid4()) for _ in range(3))
        question = 'What is the project access code?'
        cases = [(a,'ai-chat','PEBBLE-742'), (a,'open-webui','MAPLE-624'), (b,'ai-chat','INDIGO-913')]
        trace = []
        call = worker.call
        def traced(uid, route, body=None):
            trace.append(route)
            return call(uid, route, body)
        worker.call = traced
        for subject, app, code in cases:
            scope = subject, app, thread
            text = 'Books are kept on oak shelves.\n\nThe kitchen is yellow.\n\nBirds migrate in winter.\n\n' \
                   'Annual rainfall increased.\n\nThe project access code is '+code+'.\n\nTake the evening train.'
            sources = [Source(str(uuid.uuid4()), str(uuid.uuid4()), '1', 'brief.md', text)]
            for phase in ('cold', 'warm'):
                trace.clear()
                start = time.monotonic()
                hits = worker.rank(*scope, sources, question, lambda: sources)
                print(app, phase, round(time.monotonic()-start,3), trace)
                self.assertEqual(trace.count('content/batch-write'), int(phase=='cold'))
                self.assertEqual(trace.count('search/find'), 1)
                self.assertIn(code, hits[0]['text'])
                self.assertLessEqual(len(hits), 3)
                self.assertEqual(hits[0]['line'], 9)
                label = hits[0]['label']
                self.assertIn(code, worker.resolve(*scope, sources, label)['text'])
                self.assertIn('unverified', cited_answer('[[bogus]]', hits))
                for _, _, other in cases:
                    if other != code:
                        self.assertNotIn(other, str(hits))
            replaced = [Source(str(uuid.uuid4()), sources[0].grant, '2', 'brief.md', 'Save a file.')]
            with self.assertRaises(Changed):
                worker.resolve(*scope, replaced, label)
            if code == 'PEBBLE-742':
                uid, _, versions = worker.snapshot(*scope, sources)
                for version in versions:
                    from urllib.parse import urlencode
                    call(uid, 'fs?' + urlencode(dict(uri=f'viking://user/{uid}/resources/{version}', recursive='true')))
                from webos_compute.retrieval import Unavailable
                with self.assertRaises(Unavailable):
                    worker.rank(*scope, sources, question, lambda: sources)
                worker.cleanup()
                trace.clear()
                rebuilt = worker.rank(*scope, sources, question, lambda: sources)
                self.assertEqual(rebuilt, hits)
                self.assertEqual(trace.count('content/batch-write'), 1)
            with self.assertRaises(Changed):
                worker.rank(*scope, sources, question, lambda: [])
            with self.assertRaises(Changed):
                worker.resolve(*scope, [], label)
            trace.clear()
            self.assertEqual(worker.rank(*scope, [], question, lambda: []), [])
            self.assertFalse(trace)
        worker.cleanup()


class TurnTests(unittest.IsolatedAsyncioTestCase):
    async def test_compaction_has_separate_stable_job_and_no_assistant(self):
        import json
        import secrets
        import threading
        from unittest.mock import AsyncMock, Mock, patch
        import ai_chat_sso
        token, thread, job = secrets.token_urlsafe(32), str(uuid.uuid4()), str(uuid.uuid4())
        gateway = SimpleNamespace(
            key=secrets.token_bytes(32), lock=threading.Lock(), active=lambda grant: True,
            turns={token: (SimpleNamespace(subject='account'), job, time.monotonic()+60, None, None)},
            wordcraft=Mock())
        req = SimpleNamespace(headers={'Authorization': 'Bearer '+token+'.'+thread},
                              content_length=120, json=AsyncMock(side_effect=lambda: {
                                  'model':'qwen4-chat-compact',
                                  'messages':[{'role':'user','content':'Compress history.'}]}))
        with patch('webos_compute.chat_router.catalog', return_value={
                'base':'http://127.0.0.1:19135/v1', 'models':['qwen4-chat','qwen4-test-gpu'], 'auto':{'qwen4-test-gpu':19136}}), \
             patch('webos_compute.chat_router.healthy', return_value='qwen4-test-gpu'), \
             patch('webos_compute.chat_control.generate', return_value={
                 'choices':[{'message':{'content':'Summary'}}]}) as generate:
            replies = [json.loads((await ai_chat_sso.AIChat.complete(gateway, req)).text) for _ in range(2)]
        self.assertEqual(replies[0]['id'], replies[1]['id'])
        self.assertNotEqual(replies[0]['id'], 'chatcmpl-'+job)
        self.assertEqual(generate.call_args.args[1]['messages'], [{'role':'user','content':'Compress history.'}])
        gateway.wordcraft.prepare.assert_not_called()
