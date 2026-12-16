import os, time, uuid, secrets
from concurrent.futures import ThreadPoolExecutor
from webos_compute.wordcraft_turn import WordCraftTurns
from webos_compute.document_access import DocumentAccess
from principals import users, store
from types import SimpleNamespace
from pathlib import Path

user = users["alice"]
thread = str(uuid.uuid4())
turns = WordCraftTurns(secrets.token_bytes(32), os.environ["WEBOS_WORDCRAFT_MCP"])
turns.access = DocumentAccess(os.environ["TEST_CHAT_FILES_SERVICE"], lambda actor: user)
turns.access.store = store
actor = dict(
    subject=user.sub,
    sid=user.sid,
    scope=user.sub + "/" + thread,
    turn=str(uuid.uuid4()),
)
title = "Finch " + thread[:6]
with ThreadPoolExecutor() as pool:
    future = pool.submit(
        turns.save,
        actor,
        {},
        dict(
            target="new",
            title=title,
            paragraphs=[dict(kind="paragraph", text="Finch project record 742")],
        ),
    )
    for _ in range(650):
        ticket = turns.ticket_for(SimpleNamespace(subject=user.sub, sid=user.sid))
        if ticket or future.done():
            break
        time.sleep(0.1)
    if ticket:
        receipt = turns.commit(user, ticket, store)
        assert receipt["accepted"]
    assert "Saved to My Files" in future.result()
print("PASS saved WordCraft receipt", receipt["sha256"][:12], flush=True)
path = receipt["path"]
Path("wordpath").write_text(path)
