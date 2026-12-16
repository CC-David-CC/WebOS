from playwright.sync_api import sync_playwright
from pathlib import Path
import os

assets = Path(os.environ["WEBOS_TEST_VIEWER"]) / "assets/desktop"
fixture = {
    "command-registry.mjs": assets / "command-registry.mjs",
    "commands.mjs": Path(__file__).with_suffix(".mjs"),
}
for app in ("calculator", "files"):
    for path in (assets / "apps" / app).glob("*/*"):
        if path.suffix in (".css", ".mjs"):
            fixture[app + "/" + path.name] = path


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
        page.route(
            "**/fixtures/**",
            lambda route: route.fulfill(
                path=fixture[route.request.url.split("/fixtures/")[1]]
            ),
        )
        page.add_style_tag(url="/fixtures/files/index.css")
        page.evaluate("async () => { await import('/fixtures/commands.mjs'); }")
        page.wait_for_function(
            "window.codiDesktopCommands.list().some(c=>c.id==='inspect-folder')"
        )
        page.get_by_text("brief.md", exact=True).first.click(button="right")
        page.get_by_text("Ask AI Chat", exact=True).last.click()
        page.wait_for_function("window.asked?.length===3")
        assert page.evaluate("window.asked") == ["test", "/brief.md", "a" * 64]
        print("PASS packaged Files selection")
        box = f.locator("#prompt-textarea" if app == "ai-chat" else "#chat-input")
        for text, target in [
            ("/calculate 6*7", "42"),
            ("/files", "brief.md"),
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
