from playwright.sync_api import sync_playwright, expect
from pathlib import Path
import psycopg, sys

with psycopg.connect(dbname="webos_qa_compute_queue01") as db:
    owner = db.execute(
        "select subject from webos_identity.account where username='alice'"
    ).fetchone()[0]
with psycopg.connect(dbname="webos_test") as db:
    thread = db.execute(
        "select thread from webos_chat_files.file_grant where owner=%s and thread not like 'draft/%%' and path='Documents/brief.md' order by thread limit 1",
        (owner,),
    ).fetchone()[0]
with psycopg.connect(dbname="webui_test") as db:
    ui_thread = db.execute(
        "select id from chat order by created_at desc limit 1"
    ).fetchone()[0]
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context()

    def load(app):
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(
            "http://127.0.0.1:38141/lab/" + Path("nonce").read_text() + "/alice/" + app
        )
        page.locator("iframe").wait_for()
        f = page.frames[1]
        if app == "ai-chat":
            f.locator("#prompt-textarea").wait_for()
            f.goto("http://127.0.0.1:38141/ai-chat/c/" + thread)
            f.get_by_text("PEBBLE-742", exact=False).first.wait_for()
        else:
            f.locator("#chat-input").wait_for()
            f.goto("http://127.0.0.1:5187/c/" + ui_thread)
            f.get_by_text("MAPLE-624", exact=False).first.wait_for()
        return page, f

    page, f = load("ai-chat")
    print("AI history recovered")
    if "revoke" in sys.argv:
        page.get_by_text("Files in this chat", exact=False).first.click()
        page.get_by_role("button", name="Read", exact=True).click()
        expect(page.get_by_role("button", name="Read", exact=True)).to_have_attribute(
            "aria-pressed", "false"
        )
        f.locator('a[href*="webos-source"]').first.click()
        page.get_by_text(
            "This source changed or is no longer shared.", exact=True
        ).wait_for()
        print("PASS revoked link")
    else:
        f.locator('a[href*="webos-source"]').first.click()
        page.locator("dialog[open]").get_by_text(
            "PEBBLE-742", exact=False
        ).first.wait_for()
        page.get_by_text("Close", exact=True).click()
        print("PASS saved AI citation")
    page.get_by_text("Assistant", exact=True).click()
    d = page.locator("dialog[open]")
    d.get_by_text("This conversation").wait_for()
    if "profile" in sys.argv:

        def save(label):
            old = d.get_by_label("Assistant name").element_handle()
            d.get_by_text(label, exact=True).click()
            old.wait_for_element_state("hidden")

        d.get_by_label("Assistant name").fill("Finch")
        d.get_by_label("Custom instructions").fill("Use metric units.")
        save("Save profile")
        d.get_by_label("New memory", exact=False).fill("Scale 1:100")
        d.get_by_text("Remember", exact=True).click()
        page.locator("dialog[open]").last.get_by_text("Remember", exact=True).click()
        d.get_by_text("Forget", exact=True).wait_for()
        d.get_by_label("New command", exact=False).fill("/brief")
        d.get_by_label("Prompt", exact=True).fill("Answer in three bullets.")
        save("Create command")
        print("PASS saved settings")
    d.get_by_text("Close", exact=True).click()
    page, f = load("open-webui")
    print("Open WebUI history recovered")
    f.get_by_text("Source 1 · line", exact=False).first.click()
    f.locator("blockquote").get_by_text("MAPLE-624", exact=False).first.wait_for()
    print("PASS saved WebUI citation")
    page.get_by_text("Assistant", exact=True).click()
    d = page.locator("dialog[open]")
    d.get_by_text("This conversation").wait_for()
    expect(d.get_by_label("Assistant name")).to_have_value("Finch")
    expect(d.get_by_label("/brief", exact=True)).to_have_value(
        "Answer in three bullets."
    )
    if "forget" in sys.argv:
        expect(d.get_by_label("Memory 1")).to_have_value("Scale 1:100")
        d.get_by_text("Forget", exact=True).click()
        d.get_by_text("Forget", exact=True).wait_for(state="detached")
        print("PASS forget")
    print("PASS shared settings and independent histories")
    b.close()
