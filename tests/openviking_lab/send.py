from playwright.sync_api import sync_playwright
from pathlib import Path
import sys

with sync_playwright() as p:
    b = p.chromium.launch()
    app = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else "alice"
    expected = (
        "MAPLE-624"
        if app == "open-webui"
        else ("PEBBLE-742" if name == "alice" else "INDIGO-913")
    )
    page = b.new_page()
    page.set_default_timeout(17000)
    page.on("pageerror", lambda e: print("error", str(e)[:128]))
    page.goto(
        "http://127.0.0.1:38141/lab/"
        + Path("nonce").read_text()
        + "/"
        + name
        + "/"
        + app
    )
    page.locator("iframe").first.wait_for()
    f = page.frames[1]
    question = "What is the project access code? Give the code and cite the exact [[label]] of the source."
    try:
        if app == "ai-chat":
            box = f.locator("#prompt-textarea")
            box.wait_for()
            page.get_by_text("Files in this chat", exact=True).click()
            page.get_by_text("Add from My Files", exact=True).click()
            page.get_by_text("Read", exact=True).wait_for()
            box.fill(question)
            box.press("Enter")
        else:
            box = f.locator("#chat-input")
            box.wait_for()
            file = "Books are kept on oak shelves.\n\nThe kitchen is yellow.\n\nBirds migrate in winter.\n\nAnnual rainfall increased.\n\nThe project access code is MAPLE-624.\n\nTake the evening train."
            f.locator("input[type=file]").first.set_input_files(
                dict(name="brief.md", mimeType="text/markdown", buffer=file.encode())
            )
            f.get_by_text("brief.md", exact=True).first.wait_for()
            page.wait_for_timeout(1500)
            box.click()
            page.keyboard.type(question)
            f.locator("#send-message-button").click()
        f.get_by_text(expected, exact=False).first.wait_for(timeout=170000)
        page.wait_for_timeout(1800)
        if app == "ai-chat":
            f.locator('a[href*="webos-source"]').first.click()
            page.locator("dialog[open]").get_by_text(
                expected, exact=False
            ).first.wait_for()
        else:
            f.get_by_text("Source 1 · line", exact=False).first.click()
            f.locator("blockquote").get_by_text(expected, exact=False).first.wait_for()
        print("PASS", app, name, expected)
    finally:
        page.screenshot(path=app + "-" + name + ".png")
        b.close()
