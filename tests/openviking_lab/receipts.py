"""Reopen each real, paid test turn. Run in the private metered lab."""

import hashlib
import json
import os
import uuid
from pathlib import Path

import psycopg
from playwright.sync_api import expect, sync_playwright

assert os.environ["PGHOST"].startswith("/")
db = psycopg.connect(dbname="webos_qa_compute_queue01", autocommit=True)
ui = psycopg.connect(dbname="webui_test", autocommit=True)
threads = {
    uuid.uuid5(uuid.NAMESPACE_URL, f"open-webui/{user}/{chat}"): str(chat)
    for chat, user in ui.execute("SELECT id,user_id FROM chat")
}


def snapshot():
    return db.execute("""SELECT username,webos_ledger.compute_available(subject),
    (SELECT count(*) FROM webos_inference.request) FROM webos_identity.account
    WHERE username IN ('alice','bobby') ORDER BY username""").fetchall()


before = snapshot()
print(before)
cases = [
    ("alice", "LibreChat", "PEBBLE-742"),
    ("alice", "Open WebUI", "MAPLE-624"),
    ("bobby", "LibreChat", "INDIGO-913"),
]
with sync_playwright() as p:
    browser = p.chromium.launch()
    for user, label, code in cases:
        rid, turn, key, cc, msg, response, inputs, outputs = db.execute(
            """SELECT r.id,codex_turn,codex_thread,cc,messages::text,response::text,input_tokens,output_tokens
        FROM webos_inference.request r JOIN webos_identity.account a ON a.subject=r.owner
        WHERE a.username=%s AND key_label=%s AND r.status='completed' AND messages::text LIKE %s ORDER BY started_at DESC LIMIT 1""",
            (user, label, "%" + code + "%"),
        ).fetchone()
        assert (
            msg.count("Quoted evidence") == 1
            and sum(
                m["content"].count("brief.md")
                for m in json.loads(msg)
                if isinstance(m.get("content"), str)
            )
            == 3
            and "1:100" not in msg
            and ("Finch" in msg) == (user == "alice")
        )
        for _, _, value in cases:
            assert (value in msg) == (value == code) and (value in response) == (
                value == code
            )
        assert db.execute(
            """SELECT amount::int,transfer_fee::int FROM webos_ledger.operations WHERE reference='gpu:'||%s AND status='posted'""",
            (str(rid),),
        ).fetchall() == [(cc, 0)]
        ev, out = db.execute(
            "select evaluated,accepted from webos_inference.meter where request_id=%s",
            (rid,),
        ).fetchone()
        assert out == outputs and cc == (1250 * ev + 5500 * out + 999) // 1000
        print(
            user,
            label,
            hashlib.sha256(str(rid).encode()).hexdigest()[:12],
            inputs,
            ev,
            out,
            cc,
        )
        ai = label == "LibreChat"
        app = "ai-chat" if ai else "open-webui"
        page = browser.new_page()
        page.set_default_timeout(20000)
        page.goto(
            f"http://127.0.0.1:38141/lab/{Path('nonce').read_text()}/{user}/{app}"
        )
        page.locator("iframe").wait_for()
        f = page.frames[1]
        f.locator("#prompt-textarea" if ai else "#chat-input").wait_for()
        f.goto(
            "http://127.0.0.1:38141/ai-chat/c/" + str(turn)
            if ai
            else "http://127.0.0.1:5187/c/" + threads[key]
        )
        f.get_by_text(code, exact=False).first.wait_for()
        view = page if ai else f
        view.locator("summary").filter(has_text=f"{cc:,} CC").first.click()
        view.get_by_text(
            f"{cc:,} CC · completed" if ai else f"Settled · {cc} CC", exact=False
        ).first.wait_for()
        page.get_by_text("Assistant", exact=True).click()
        dialog = page.locator("dialog[open]")
        expect(dialog.get_by_label("Assistant name")).to_have_value(
            "Finch" if user == "alice" else ""
        )
        expect(dialog.get_by_label("Memory 1", exact=True)).to_have_count(0)
        if user == "alice":
            expect(dialog.get_by_label("/brief", exact=True)).to_have_value(
                "Answer in three bullets."
            )
        else:
            expect(dialog.get_by_label("/brief", exact=True)).to_have_count(0)
        dialog.get_by_text("Close", exact=True).click()
        page.screenshot(path=f"paid-{app}-{user}.png")
        if ai:
            f.locator('a[href*="webos-source"]').first.click()
            page.locator("dialog[open]").get_by_text(code, exact=False).first.wait_for()
        else:
            f.get_by_text("Source 1 · line", exact=False).first.click()
            f.locator("blockquote").get_by_text(code, exact=False).first.wait_for()
        page.close()
    browser.close()
assert before == snapshot()
print("PASS reopened settled receipts and citations without generation or charge")
