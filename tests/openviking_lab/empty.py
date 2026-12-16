"""First-turn controls and an attachment-free request in the real AI Chat browser."""

from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(20000)
    page.goto(
        "http://127.0.0.1:38141/lab/" + Path("nonce").read_text() + "/alice/ai-chat"
    )
    page.locator("iframe").first.wait_for()
    frame = page.frames[1]
    box = frame.locator("#prompt-textarea")
    box.wait_for()
    page.get_by_text("Assistant", exact=True).click()
    dialog = page.locator("dialog[open]")
    dialog.get_by_text("Defaults for this chat app").wait_for()
    for text in ("Use saved profile", "Search attached documents"):
        checkbox = dialog.get_by_label(text, exact=False)
        checkbox.uncheck()
        page.wait_for_function("!document.querySelector('dialog[open] input:disabled')")
    dialog.get_by_text("Close", exact=True).click()
    box.fill("What is 11 plus 12? Give the number only.")
    box.press("Enter")
    frame.get_by_text("23", exact=False).first.wait_for(timeout=90000)
    assert not frame.locator('a[href*="webos-source"]').count()
    page.get_by_text("Assistant", exact=True).click()
    dialog.get_by_text("This conversation").wait_for()
    assert not dialog.get_by_label("Use saved profile", exact=False).is_checked()
    assert not dialog.get_by_label(
        "Search attached documents", exact=False
    ).is_checked()
    print("PASS new thread, no sources, app defaults retained")
    browser.close()
