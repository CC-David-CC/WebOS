"""Keep unrelated posting consumers independent when they share a signed session."""
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import sys
from unittest import TestCase

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))

from signed_postings import SignedPostings
from webos_storage.policy import Denied


class Store:
    def __init__(self, delays):
        self.delays = delays
        self.committed = []
        self.transactions = 0

    @contextmanager
    def tree(self, principal):
        self.transactions += 1
        database = SimpleNamespace(execute=self.execute)
        yield database
        self.committed.append(principal.sub)

    def execute(self, command):
        delay = self.delays[command]
        if isinstance(delay, Exception):
            raise delay
        return SimpleNamespace(fetchone=lambda: (delay,))


class SignedPostingTests(TestCase):
    def setUp(self):
        self.principal = SimpleNamespace(sub='signed account')

    def test_default_wait_uses_earliest_consumer(self):
        store = Store({'rent': 40, 'time': 10})
        queue = SignedPostings(store, ('rent', 'time'))
        self.assertEqual(queue.advance(self.principal), 10)
        self.assertEqual(store.committed, [self.principal.sub]*2)
        self.assertEqual(store.transactions, 2)

    def test_failed_consumer_does_not_block_another_transaction(self):
        store = Store({'rent': RuntimeError(), 'time': 0})
        queue = SignedPostings(store, ('rent', 'time'))
        with self.assertLogs('signed_postings', 'ERROR'):
            self.assertEqual(queue.advance(self.principal), 0)
        self.assertEqual(store.committed, [self.principal.sub])

    def test_denied_consumer_does_not_keep_an_idle_session(self):
        store = Store({'rent': Denied('Session ended'), 'time': None})
        queue = SignedPostings(store, ('rent', 'time'))
        self.assertIsNone(queue.advance(self.principal))
        self.assertEqual(store.committed, [self.principal.sub])
        queue.close()
        queue.notify(self.principal)
        self.assertFalse(queue.sessions)
