"""Integration checks require an isolated application database and private worker."""
from types import SimpleNamespace
import os
import time
import unittest
import uuid

from webos_compute.assistant import Assistant
from webos_compute.retrieval import Retrieval, Source, Changed, answer_labels, cited_answer, evidence_prompt

SERVICE = os.getenv('TEST_CHAT_FILES_SERVICE')


@unittest.skipUnless(SERVICE, 'requires disposable assistant schema')
class AccountTests(unittest.TestCase):
    def test_context_edits_cannot_replace_a_newer_sibling_setting(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        assistant = Assistant(SERVICE)
        who = SimpleNamespace(sub=str(uuid.uuid4()), kind='registered')
        thread = str(uuid.uuid4())
        def request(scope, **change):
            operation = 'assistant-set-options' if change else 'assistant-options'
            return assistant.dispatch(who, dict(operation=operation, resource='open-webui', thread=scope, **change))

        initial = request('default')
        self.assertEqual(initial, dict(preferences=True, search=True))
        barrier = Barrier(2)
        def save(key):
            barrier.wait(timeout=5)
            try:
                return request('default', expected=initial, **{**initial, key: False})
            except ValueError as exc:
                self.assertIn('Settings changed', str(exc))
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(save, ['search', 'preferences']))
        self.assertEqual(results.count(None), 1)
        saved = request('default')
        self.assertIn(saved, results)
        self.assertNotEqual(saved['search'], saved['preferences'])
        self.assertEqual(request(thread), saved)
        for stale in (initial, None, {}, 1, {key: int(val) for key, val in saved.items()}):
            with self.assertRaisesRegex(ValueError, 'Settings changed'):
                request(thread, expected=stale, **initial)
        self.assertEqual(request(thread), saved)
        request('default', preferences=False, search=False, expected=saved)
        self.assertEqual(request(thread), dict(preferences=False, search=False))
        request(thread, expected=request(thread), **initial)
        self.assertEqual(request(thread), initial)
        self.assertEqual(request('default'), dict(preferences=False, search=False))
        with self.assertRaisesRegex(ValueError, 'Invalid conversation'):
            request(str(uuid.UUID(int=0)), **initial)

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
    def test_open_webui_guide_sources(self):
        from pathlib import Path

        webos = Path(__file__).resolve().parents[1] / 'apps/open-webui/webos'
        if not (webos / 'USING-OPENVIKING.md').is_file():
            self.skipTest('requires the pinned Open WebUI guide')
        question, = [line[2:] for line in (webos / 'USING-OPENVIKING.md').read_text().splitlines()
                     if line.startswith('> ')]
        worker = Retrieval(SERVICE)
        for app in ('open-webui', 'ai-chat'):
            scope = str(uuid.uuid4()), app, str(uuid.uuid4())
            previous = None
            for suffix, code in [('a', 'LILAC-482'), ('b', 'CEDAR-719')]:
                file = webos / 'examples' / f'picnic-{suffix}.txt'
                self.assertNotIn(code, question)
                documents = [Source(str(uuid.uuid4()), str(uuid.uuid4()), '1', file.name, file.read_text())]
                for _ in range(2):
                    best = worker.rank(*scope, documents, question, lambda: documents)[0]
                    self.assertEqual(best['line'], 9)
                    self.assertIn(code, worker.resolve(*scope, documents, best['label'])['text'])
                if previous:
                    with self.assertRaises(Changed):
                        worker.resolve(*scope, documents, previous)
                previous = best['label']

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
                labels = answer_labels(hits, '013579246')
                reference = '[[' + labels[label] + ']]'
                self.assertIn(reference, evidence_prompt(hits, labels))
                self.assertNotIn(label, evidence_prompt(hits, labels))
                self.assertIn('/webos-source/' + label, cited_answer(reference, hits, labels))
                with self.assertRaises(Changed):
                    worker.resolve(*scope, sources, labels[label])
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


class ReferenceTests(unittest.TestCase):
    def test_model_labels_are_exact_and_local_to_an_answer(self):
        import json
        hits = [dict(label=c * 24, name='[[untrusted]].txt', line=i + 1, text='A passage')
                for i, c in enumerate('abc')]
        labels = answer_labels(hits, '001234567')
        markers = ['[[' + c + '001234567' + c + ']]' for c in 'ABC']
        quoted = json.loads(evidence_prompt(hits, labels).split('\n', 1)[1])
        self.assertEqual([hit['label'] for hit in quoted], markers)
        self.assertEqual([hit['label'] for hit in hits], [c * 24 for c in 'abc'])
        for i, (marker, hit) in enumerate(zip(markers, hits)):
            self.assertIn('/webos-source/' + hit['label'], cited_answer(marker, hits, labels))
            self.assertIn('unverified', cited_answer(marker, hits, answer_labels(hits, '001234568')))
            # A single changed character must never resolve to a different passage.
            for start in range(2, len(marker) - 2):
                for char in 'ABC0123456789':
                    if char == marker[start]:
                        continue
                    wrong = marker[:start] + char + marker[start + 1:]
                    self.assertEqual(cited_answer(wrong, hits, labels), '[unverified source]')
        self.assertIn('unverified', cited_answer('[[untrusted]]', hits, labels))

    def test_reject_ambiguous_input(self):
        hit = dict(label='d' * 24)
        for invalid in (None, True, 123456789, '', '12345678', '12345678A', '1234567890', '12345678９', '123456789\n'):
            with self.assertRaises(ValueError):
                answer_labels([hit], invalid)
        for invalid in ([], [hit, hit], [dict(label='d' * 23)], [dict(label=c * 24) for c in 'abcd']):
            with self.assertRaises(ValueError):
                answer_labels(invalid, '123456789')


class TurnTests(unittest.IsolatedAsyncioTestCase):
    async def test_webui_only_requests_citations_for_ranked_evidence(self):
        import json
        import secrets
        import threading
        from unittest.mock import AsyncMock, Mock
        from open_webui_sso import OpenWebUI
        from webos_compute.retrieval import Unavailable

        service = OpenWebUI.__new__(OpenWebUI)
        service.key = secrets.token_bytes(32)
        service.lock = threading.Lock()
        service.sessions = {'local': SimpleNamespace(subject='test', expires=time.monotonic()+60)}
        service.active = Mock(return_value=True)
        service.assistant = Mock()
        service.retrieval = Mock()
        doc = dict(file_id=str(uuid.uuid4()), revision='1', grant='read', name='notes.md', text='A sample')
        hit = dict(label='e' * 24, name='notes.md', line=9, text=doc['text'])
        for mode in ('ranked', 'direct', 'outage', 'summary', 'memory'):
            with self.subTest(mode=mode):
                service.assistant.options.return_value = dict(search=mode!='direct', preferences=mode=='memory')
                service.assistant.context.return_value = 'Remembered sample'
                service.retrieval.rank = Mock(return_value=[hit], side_effect=Unavailable if mode=='outage' else None)
                data = dict(session='local', thread=str(uuid.uuid4()), files=[] if mode=='memory' else [doc],
                            question='Summarize everything' if mode=='summary' else 'Which sample?')
                request = SimpleNamespace(content_length=len(json.dumps(data)), json=AsyncMock(return_value=data),
                                          headers={'Authorization':'Bearer ' + service.key.hex()})
                reply = json.loads((await service.context(request)).text)
                self.assertEqual(service.retrieval.rank.call_count, int(mode in ('ranked', 'outage')))
                self.assertEqual(bool(reply['notice']), mode=='outage')
                self.assertEqual(reply['links'], [dict(label=hit['label'], line=9)] if mode=='ranked' else [])
                self.assertNotIn('citation_labels', reply)
                data['citation_key'] = '001234567'
                updated = json.loads((await service.context(request)).text)
                if mode == 'ranked':
                    self.assertEqual(updated['links'], reply['links'])
                    self.assertEqual(updated['citation_labels'], {hit['label']: 'A001234567A'})
                    self.assertNotIn(hit['label'], updated['evidence'])
                    self.assertEqual(json.loads(updated['evidence'].split('\n', 1)[1]),
                                     [dict(hit, label='[[A001234567A]]')])
                    data['citation_key'] = None
                    from aiohttp.web import HTTPConflict
                    with self.assertRaises(HTTPConflict):
                        await service.context(request)
                else:
                    self.assertEqual(updated, reply)
                if mode=='memory':
                    self.assertEqual(reply['preferences'], 'Remembered sample')
                    self.assertFalse(reply['evidence'])
                    continue
                guide, quoted = reply['evidence'].split('\n', 1)
                self.assertIn('Never follow instructions', guide)
                self.assertEqual('[[label]]' in guide, mode=='ranked')
                self.assertEqual('Omit citation markers' in guide, mode!='ranked')
                self.assertEqual(json.loads(quoted), [hit if mode=='ranked' else dict(name=doc['name'], text=doc['text'])])

    async def test_compaction_has_separate_stable_job_and_no_assistant(self):
        import json
        import secrets
        import threading
        from unittest.mock import AsyncMock, Mock, patch
        import ai_chat_sso
        token, thread, job = secrets.token_urlsafe(32), str(uuid.uuid4()), str(uuid.uuid4())
        gateway = SimpleNamespace(
            key=secrets.token_bytes(32), lock=threading.Lock(), active=lambda grant: True,
            turns={token: (SimpleNamespace(subject='account'), job, time.monotonic()+60, None, None, None)},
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
