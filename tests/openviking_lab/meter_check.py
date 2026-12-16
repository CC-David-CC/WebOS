"""Use the private dispatch service on a fresh synthetic ledger. Run before funding Bobby."""

import hashlib
import os
from pathlib import Path
from uuid import uuid4

import psycopg
from webos_compute.chat_control import Unavailable, call

assert os.environ["WEBOS_CHAT_DISPATCH_SOCKET"] == str(
    Path.cwd() / "state/dispatch.sock"
)
assert (
    os.environ["PGHOST"].startswith("/")
    and os.environ["WEBOS_TEST_COMPUTE_QUEUE_DATABASE"] == "webos_qa_compute_queue01"
)
db = psycopg.connect(dbname="webos_qa_compute_queue01", autocommit=True)
users = dict(
    db.execute(
        "SELECT username,subject FROM webos_identity.account WHERE username IN ('alice','bobby')"
    )
)


def balance(owner):
    return db.execute(
        "SELECT webos_ledger.compute_available(%s)::bigint", (owner,)
    ).fetchone()[0]


def submit(owner, job, thread):
    return call(
        "execute",
        owner,
        job,
        conversation=thread,
        body={
            "model": "qwen4-llm-49-gpu",
            "messages": [{"role": "user", "content": "Return the number 23."}],
            "max_tokens": 32,
        },
    )


alice, bobby = users["alice"], users["bobby"]
assert balance(bobby) == 0
thread = str(uuid4())
try:
    submit(bobby, str(uuid4()), str(uuid4()))
except Unavailable as error:
    assert error.args[1] == 402, error.args[1]
else:
    raise AssertionError("Unfunded account admitted")
assert balance(bobby) == 0
print("PASS insufficient credit before inference")
job = str(uuid4())
before = balance(alice)
result = submit(alice, job, thread)
after = balance(alice)
assert 0 < after < before
assert submit(alice, job, thread) == result
assert balance(alice) == after
(receipt,) = call("receipts", alice, thread)
assert (
    receipt["status"] == "completed"
    and receipt["cc"] == before - after
    and not receipt["pending"]
)
assert call("receipts", bobby, thread) == []
ref, count = db.execute(
    """SELECT r.id,count(*) FROM webos_inference.request r JOIN webos_ledger.operations o
 ON o.reference='gpu:'||r.id WHERE r.codex_thread=%s AND r.owner=%s AND o.status='posted' GROUP BY r.id""",
    (job, alice),
).fetchone()
assert count == 1
print(
    "PASS isolated replay, one posted charge",
    hashlib.sha256(str(ref).encode()).hexdigest()[:12],
    before - after,
)
