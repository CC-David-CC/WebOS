"""Sealed Open WebUI replay through Desktop and a selected browser program.

Run alongside assistant_wordcraft_browser.py using the same --viewer,
--overlay, --renderer and --webui options. No provider or WebOS account.
"""

import argparse
import asyncio
import json
import mimetypes
import os
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import patch
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect
from assistant_wordcraft_browser import DESKTOP, FILE, THREAD, Fixture, HTML, local

# Playwright's service_workers=block makes registration return undefined.
# Select JupyterLite's native unsupported-worker fallback in this iframe.
NO_WORKER = """if (location.pathname.includes('/node_modules/jupyterlite/')) {
  Object.defineProperty(navigator,'serviceWorker',{value:undefined});
}"""


class ProgramFixture(Fixture):
    def __init__(self, options):
        super().__init__(options)
        self.arm = options.program == "terminal-arm64"

    async def route(self, route):
        url = urlsplit(route.request.url)
        if url.netloc != "desktop.invalid" or route.request.method != "GET":
            return await super().route(route)
        rel = url.path.lstrip("/")
        if not rel:
            headers = (
                {
                    "Cross-Origin-Opener-Policy": "same-origin",
                    "Cross-Origin-Embedder-Policy": "require-corp",
                }
                if self.arm
                else {}
            )
            return await route.fulfill(
                body=HTML, content_type="text/html; charset=utf-8", headers=headers
            )
        if rel == "desktop-apps.js":
            return await route.fulfill(
                path=local(self.roots, rel), content_type="text/javascript; charset=utf-8"
            )
        if not self.arm or not rel.startswith(("assets/terminal/arm64/", "storage/browser/")):
            return await super().route(route)
        target = local(self.roots, rel)
        headers = {"Accept-Ranges": "bytes"}
        mime = mimetypes.guess_type(rel)[0] or "application/octet-stream"
        part = route.request.headers.get("range", "")
        if not part:
            return await route.fulfill(path=target, headers=headers, content_type=mime)
        size = target.stat().st_size
        start, end = part.removeprefix("bytes=").split("-")
        start = int(start)
        end = min(int(end) + 1, size) if end else size
        headers["Content-Range"] = f"bytes {start}-{end-1}/{size}"
        with target.open("rb") as file:
            file.seek(start)
            return await route.fulfill(
                status=206, body=file.read(end - start), headers=headers, content_type=mime
            )


async def replay(page, fixture, program):
    from open_webui.utils.webos_commands import open_commands
    from open_webui.utils.webos_graphics import Review

    await page.goto(DESKTOP + "/")
    await page.add_script_tag(url=DESKTOP + "/desktop-apps.js")
    css = local(fixture.roots, "style.css").read_text()
    await page.add_style_tag(
        content=css[
            css.index("/* Both chat hosts") : css.index(".chat-assistant-settings { color-scheme:")
        ]
        + """@media(max-width:600px){
           body {height:100dvh;flex-direction:column}
           .window,.window:last-child{width:100%;height:50%;min-height:0}
        }"""
    )
    await page.evaluate("id=>window.fixtureProgram=id", program)
    await page.add_script_tag(path=Path(__file__).with_name("assistant_program_host.js"))
    await page.wait_for_function("state.ready.length===2 || state.errors.length", timeout=120000)
    assert not await page.evaluate("state.errors"), await page.evaluate("state")
    # Mount completion can precede the initial WebUI frame navigation.
    await page.frame_locator('.window[data-app-id="open-webui"] iframe').locator(
        "#chat-input"
    ).wait_for(timeout=90000)
    chat = next(f for f in page.frames if f.url.startswith("https://chat.invalid/"))
    if program == "notebook":
        await page.get_by_text("Browser Python notebook ready.", exact=False).wait_for(timeout=120000)
        native = next(f for f in page.frames if "jupyterlite/lab/" in f.url)
        await native.evaluate(
            """()=>{window.book=jupyterapp.shell.currentWidget.content;
            window.original=book.activeCell;window.source=()=>original.model.sharedModel.getSource()}"""
        )
        assert await native.evaluate("source().includes('Mean:')")

    async def submit(prompt):
        # Use keyboard events. Pasting or replacing the DOM bypasses Tiptap's
        # input rules and would hide a conversion of * to × or quotes to curls.
        fixture.posted.clear()
        await chat.locator("#chat-input").click()
        await page.keyboard.type(prompt)
        await chat.locator("#send-message-button").click()
        await asyncio.wait_for(fixture.posted.wait(), 10)
        await chat.wait_for_url("**/c/" + THREAD)
        raw = fixture.payload["user_message"]["content"]
        assert raw == prompt, (prompt, raw)
        print("Submitted", raw)
        return fixture.payload

    async def finish(text):
        fixture.finished = text
        fixture.send(dict(type="chat:completion", data=dict(content=text, done=True)))
        await chat.get_by_text(text.splitlines()[0][:26], exact=False).first.wait_for()
        fixture.send(dict(type="chat:active", data=dict(active=False)))
        await expect(chat.get_by_role("button", name="Stop", exact=True)).to_have_count(0)

    menu = page.get_by_role("button", name="Sources and tools", exact=True)
    choice = page.locator(".chat-live-choice button")
    strip = page.locator(".chat-live-strip")

    async def grant():
        if not await choice.is_visible():
            await menu.click()
        await expect(choice).to_have_count(1)
        print("Consent", await choice.inner_text())
        await choice.click()
        await strip.wait_for()

    async def stop():
        await strip.get_by_role("button", name="Stop", exact=True).click()
        await expect(strip).to_be_hidden()

    async def offer(prompt, *steps, reselect=False, unbound=False, confirm=False):
        body = await submit(prompt)
        assert body["chat_id"] == THREAD and body["session_id"] == "tab" and not body.get("queue")

        async def selected():
            return fixture.payload is body and chat.url.endswith("/c/" + THREAD)

        review = Review(fixture.call, selected, "tab")
        review.instruction = body["user_message"]["content"]
        if confirm:
            review.source_ids = frozenset([FILE])
        if reselect:
            await stop()
            await grant()
        tools = await open_commands(fixture.call, "tab", review=review, confirm=confirm)
        print("Offer", review.craft_mode, review.program_steps, list(tools))
        if unbound:
            assert not review.live_craft
            assert not any(
                name.startswith(("webos_terminal_arm64_", "webos_notebook_")) for name in tools
            )
            return
        if reselect or confirm:
            assert not tools and review.craft_mode == ("program-sources" if confirm else "blocked")
            return
        assert review.live_craft
        assert review.program_steps == steps
        prefix = "webos_" + program.replace("-", "_") + "_"
        assert set(tools) == {prefix + step.replace("-", "_") for step in steps}
        return review, {tool["callable"].program_command: tool["callable"] for tool in tools.values()}

    async def invoke(tool, **args):
        review, index, checked = tool.editor_review(args)
        assert await review.approve(index, checked, "fixture")
        result = json.loads(await tool(**args))
        print("Result", tool.program_command, result)
        return result

    async def stop_while_checking(tool, **args):
        # Only the mock policy lookup is paused. The renderer, grant, dispatch
        # and trusted Stop button use the shipped code throughout.
        await page.evaluate("state.holdPolicy=true")
        pending = asyncio.create_task(invoke(tool, **args))
        await page.wait_for_function("typeof state.resumePolicy==='function'", timeout=5000)
        try:
            await stop()
        finally:
            await page.evaluate("state.resumePolicy()")
        assert "error" in await pending
        print("Stop during permission check blocked dispatch")

    await submit("""Keep print(6*7) -- "double" and 'single' literal.""")
    await finish("Offline greeting")
    await offer(
        "Run the selected cell." if program == "notebook" else "In Terminal, run echo STOPPED.",
        unbound=True,
    )
    await finish("No live program permission.")
    await grant()
    # A source-enabled approval flow cannot be promoted into a live program action.
    await offer(
        "Run the selected cell." if program == "notebook" else "In Terminal, run echo STOPPED.",
        confirm=True,
    )
    await finish("A restricted request cannot control programs.")
    if program == "terminal-arm64":
        request = "In Terminal, run echo $((11*13)) and read the output."
        review, tools = await offer(request, "terminal-send", "terminal-read")
        assert await invoke(tools["terminal-send"], text="echo $((11*13))") == dict(status="sent")
        assert "\n143\n" in (await invoke(tools["terminal-read"]))["text"]
        print("Receipt", review.receipt())
        await finish(review.receipt())
        prompt = "In Terminal, run echo STOPPED."
        await offer(prompt, reselect=True)
        await finish("Stopped before discovery.")
        review, tools = await offer(prompt, "terminal-send")
        await page.focus(".terminal-input")
        await page.keyboard.type("echo HUMAN")
        await page.keyboard.press("Enter")
        await expect(strip).to_contain_text("in control")
        assert "error" in await invoke(tools["terminal-send"], text="echo STOPPED")
        await finish("Manual terminal input took over.")
        review, tools = await offer(prompt, "terminal-send")
        await stop_while_checking(tools["terminal-send"], text="echo STOPPED")
        text = await page.locator("[data-serial-view]").inner_text()
        assert "STOPPED" not in text and "HUMAN" in text and "143" in text, text
        await finish("That terminal request stopped.")
        assert not await page.evaluate("state.errors")
        return
    code = "print(6*7)"
    edit = "Replace the selected cell with " + code
    request = edit + " and read it back."
    review, tools = await offer(request, "notebook-write", "notebook-read")
    assert await invoke(tools["notebook-write"], source=code) == dict(status="changed", cell=1)
    await expect(strip).to_contain_text("Step 1")
    assert await invoke(tools["notebook-read"]) == dict(cell=1, source=code, truncated=False)
    await expect(strip).to_contain_text("Step 2")
    assert await native.evaluate("source()") == code
    assert await native.evaluate("original.model.executionCount===null")
    print("Receipt", review.receipt())
    await finish(review.receipt())
    review, tools = await offer(
        "Run the selected cell and show the output.", "notebook-run", "notebook-output"
    )
    assert await invoke(tools["notebook-run"]) == dict(status="completed", cell=1)
    assert await invoke(tools["notebook-output"]) == dict(cell=1, text="42\n", truncated=False)
    assert (
        await native.evaluate(
            "book.activeCell===original&&original.model.outputs.get(0).streamText.text"
        )
        == "42\n"
    )
    print("Receipt", review.receipt())
    await finish(review.receipt())
    await offer(edit, reselect=True)
    await finish("Stopped before discovery.")
    later = "print(999)"
    prompt = "Replace the selected cell with " + later
    review, tools = await offer(prompt, "notebook-write")
    await native.evaluate("""async()=>{await jupyterapp.commands.execute('notebook:insert-cell-below');
        window.nextCell=book.activeCell;book.activeCellIndex=0;}""")
    await expect(strip).to_contain_text("in control")
    stale = await invoke(tools["notebook-write"], source=later)
    assert "error" in stale
    await finish("Selection changed. Please ask again.")
    review, tools = await offer(prompt, "notebook-write")
    await stop_while_checking(tools["notebook-write"], source=later)
    assert await native.evaluate(
        "expected=>source()===expected && nextCell.model.sharedModel.getSource()===''", code
    )
    await finish("That notebook request stopped.")
    assert not await page.evaluate("state.errors")


async def main(options):
    # Import only the pure Python command broker, without the app initializer.
    modules = {}
    for name in ("open_webui", "open_webui.utils"):
        module = ModuleType(name)
        module.__path__ = [str(options.webui / "backend" / name.replace(".", "/"))]
        modules[name] = module
    with patch.dict(sys.modules, modules), patch.dict(os.environ, WEBOS_PARENT_ORIGIN=DESKTOP):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(
                args=[
                    "--disable-background-networking",
                    "--host-resolver-rules=MAP * ~NOTFOUND",
                    "--use-angle=swiftshader",
                    "--enable-unsafe-swiftshader",
                ]
            )
            try:
                fixture = ProgramFixture(options)
                context = await browser.new_context(
                    viewport=(
                        {"width": 390, "height": 844}
                        if options.phone
                        else {"width": 1340, "height": 760}
                    ),
                    service_workers="block",
                    has_touch=options.phone,
                )
                await context.route("**/*", fixture.route)
                await context.route_web_socket("**/*", fixture.connect)
                await context.add_init_script(NO_WORKER)
                page = await context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.set_default_timeout(20000)
                page.on(
                    "console",
                    lambda m: print(m.type, m.text[:220]) if m.type in ("warning", "error") else None,
                )
                page.on("pageerror", lambda e: print("Page error", e))
                try:
                    await replay(page, fixture, options.program)
                finally:
                    if options.proof:
                        print("UI", (await page.locator("body").inner_text())[:540])
                        await page.screenshot(path=options.proof)
                assert not errors, errors
                print("PASS live program interaction, verification, takeover and Stop")
            finally:
                await browser.close()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable all test assertions.")
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--viewer",
        type=Path,
        required=True,
        help="Assembled Desktop static root with the native program",
    )
    parser.add_argument(
        "--overlay", type=Path, help="Optional sparse Desktop overlay in the same layout"
    )
    parser.add_argument(
        "--webui",
        type=Path,
        default=root / "apps/open-webui",
        help="Open WebUI checkout (default apps/open-webui)",
    )
    parser.add_argument(
        "--renderer", type=Path, help="Compiled Open WebUI renderer (default WEBUI/build)"
    )
    parser.add_argument(
        "--phone", action="store_true", help="390 x 844 touch viewport with two stacked visible windows"
    )
    parser.add_argument("--program", choices=["notebook", "terminal-arm64"], default="notebook")
    parser.add_argument("--proof", type=Path, help="Optional final screenshot path")
    args = parser.parse_args()
    args.renderer = args.renderer or args.webui / "build"
    asyncio.run(main(args))
