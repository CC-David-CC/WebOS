from playwright.sync_api import sync_playwright
from pathlib import Path

with sync_playwright() as p:
    b = p.chromium.launch()
    for app in ["ai-chat", "open-webui"]:
        page = b.new_page()
        page.on("pageerror", lambda e: print(str(e)[:150]))
        page.set_default_timeout(17000)
        page.on("dialog", lambda dialog: (print(dialog.message), dialog.accept()))
        page.goto(
            "http://127.0.0.1:38141/lab/" + Path("nonce").read_text() + "/alice/" + app
        )
        page.locator("iframe").wait_for()
        f = page.frames[1]
        page.add_script_tag(path="commands.js")
        box = f.locator("#prompt-textarea" if app == "ai-chat" else "#chat-input")
        for text, target in [
            ("/calculate 6*7", "42"),
            ("/files /Documents", "brief.md"),
            ("/open Calculator", "Opened Calculator"),
            ("/weather London", "London, GB"),
        ]:
            box.wait_for()
            box.click()
            page.keyboard.press("Control+a")
            page.keyboard.type(text)
            page.keyboard.press("Enter")
            page.locator("dialog[open] button").last.click()
            try:
                page.locator(".chat-assistant-bar").get_by_text(
                    target, exact=False
                ).wait_for()
            finally:
                print(app, page.locator(".chat-assistant-bar").inner_text())
        page.close()
