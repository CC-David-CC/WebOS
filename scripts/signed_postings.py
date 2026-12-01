"""Drain internal posting queues under current signed-in Files authority."""
import logging
import threading
import time

from webos_storage.policy import Denied


class SignedPostings:
    def __init__(self, store, commands):
        self.store = store
        self.commands = tuple(commands)
        self.sessions = {}
        self.condition = threading.Condition()
        self.stopped = False
        self.thread = threading.Thread(target=self.run, name='signed-postings', daemon=True)

    def notify(self, principal):
        with self.condition:
            if not self.stopped:
                self.sessions[principal.sub] = (time.monotonic(), principal)
                self.condition.notify()

    def close(self):
        with self.condition:
            self.stopped = True
            self.sessions.clear()
            self.condition.notify()

    def advance(self, principal):
        # Transactions are independent so an unavailable queue does not hold
        # up an unrelated app's work.
        waits = []
        for command in self.commands:
            try:
                with self.store.tree(principal) as db:
                    delay, = db.execute(command).fetchone()
            except Denied:
                continue
            except Exception:
                logging.getLogger(__name__).exception('Signed posting queue unavailable')
                delay = 15
            if delay is not None:
                waits.append(max(0, delay))
        return min(waits, default=None)

    def run(self):
        while True:
            with self.condition:
                if self.stopped:
                    return
                if not self.sessions:
                    self.condition.wait()
                    continue
                due, principal = min(self.sessions.values(), key=lambda pair: pair[0])
                delay = due - time.monotonic()
                if delay > 0:
                    self.condition.wait(delay)
                    continue
                del self.sessions[principal.sub]
            if principal.deadline <= time.time():
                continue
            delay = self.advance(principal)
            if delay is not None:
                with self.condition:
                    if not self.stopped:
                        self.sessions.setdefault(principal.sub, (time.monotonic() + delay, principal))
