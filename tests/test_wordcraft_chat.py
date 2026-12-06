import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from webos_compute.wordcraft import document_bytes
from webos_compute.wordcraft_turn import WordCraftTurns


class VersionedFiles:
    def __init__(self):
        self.files = {}

    def put(self, principal, path, data, *, previous_sha256):
        from hashlib import sha256
        key = principal.sub, path
        before = self.files.get(key)
        if previous_sha256 != (sha256(before).hexdigest() if before else None):
            raise ValueError('File version conflict')
        self.files[key] = data
        return {'sha256':sha256(data).hexdigest()}


class DocumentTurnTest(unittest.TestCase):
    def test_scoped_revisions_and_concurrent_editor(self):
        turns = WordCraftTurns(b'z' * 32, '/unused')
        actor = {'subject': 'alice', 'sid': 'browser', 'scope': 'alice/c1'}
        page = SimpleNamespace(subject='alice', sid='browser')
        alice = SimpleNamespace(sub='alice', sid='browser', kind='registered')
        bob = SimpleNamespace(sub='bob', sid='browser', kind='registered')
        store = VersionedFiles()
        history = []

        def turn(text, target):
            docs, _, tool = turns.prepare(actor['scope'], history)
            self.assertIn(target, tool['function']['parameters']['properties']['target']['enum'])
            args = {'title': 'Agenda', 'target': target, 'paragraphs': [{'kind':'paragraph','text':text}]}
            future = pool.submit(turns.save, actor, docs, args)
            deadline = time.monotonic()+4
            while not (ticket := turns.ticket_for(page)):
                self.assertLess(time.monotonic(), deadline)
                time.sleep(.01)
            self.assertEqual(turns.commit(bob, ticket, store), {'accepted':False})
            if text == 'conflicting change':
                with self.assertRaisesRegex(ValueError, 'version conflict'):
                    turns.commit(alice, ticket, store)
            else:
                turns.commit(alice, ticket, store)
            history.append({'role':'assistant','content':future.result(timeout=3)})

        with ThreadPoolExecutor(1) as pool, patch('webos_compute.wordcraft_turn.native_save',
                                                    side_effect=lambda p, _: document_bytes(p)):
            turn('first version', 'new')
            turn('second version', 'Agenda.docx')
            turn('third version', 'Agenda.docx')
            self.assertEqual(len(store.files), 1)
            self.assertEqual(turns.prepare('alice/another-thread',history)[0], {})
            self.assertEqual(turns.prepare('bob/c1',history)[0], {})
            store.files['alice','Documents/Agenda.docx'] = b'manual save'
            with self.assertRaisesRegex(ValueError,'version conflict'):
                turn('conflicting change', 'Agenda.docx')
            self.assertEqual(store.files['alice','Documents/Agenda.docx'], b'manual save')
