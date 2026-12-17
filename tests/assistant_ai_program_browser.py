"""Sealed AI Chat browser controls on real ARM64 and Notebook bundles.

Python 3.11+, local Chromium and Playwright. No network, credentials or model.
Use --viewer for the existing static build and --overlay for a partial rebuild.
"""

import argparse
import asyncio
import json
import mimetypes
import re
import runpy
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote, urlsplit

from playwright.async_api import async_playwright, expect

ORIGIN = "https://desktop.invalid"
THREAD = "aaaaaaaa-1111-4222-8333-123456789abc"
OTHER_THREAD = "bbbbbbbb-1111-4222-8333-123456789abc"
HTML = """<!doctype html><meta charset=utf-8><style>
body {display:grid;grid-template-columns: 54% 46%;grid-template-rows:50% 38% 12%;height:100vh;margin:0}
.window {display:flex;flex-direction:column;min-height:0;min-width:0;overflow:hidden}
.window[hidden] {display:none!important}
.window-content {flex:1;min-height:0}
.window:first-child {grid-row:1/4}
@media (max-width:500px) {body {display:block}.window{height:100%}}
</style><body></body>"""
COMPOSER = """<!doctype html><meta charset=utf-8>
<textarea data-testid="text-input"></textarea><button>Send</button>
<script>
history.replaceState({},'', '/ai-chat/c/THREAD');
document.querySelector('button').onclick=async()=>{
  const text=document.querySelector('textarea').value;
  window.receipt=await (await fetch('/ai-chat/api/agents/chat/Qwen',{
    method:'POST',body:JSON.stringify({text,conversationId:location.pathname.split('/').pop()})
  })).json();
};
</script>""".replace("THREAD", THREAD)


class Fixture:
    def __init__(self, options):
        self.craft = SimpleNamespace(**runpy.run_path(str(options.webos / "scripts/webos_compute/craft.py")))
        self.roots = [p.resolve() for p in (options.overlay, options.viewer) if p]
        self.connections = asyncio.Queue()
        self.pending = {}
        self.errors = []
        self.epoch = 0
        self.sequence = 0

    def local(self, name):
        for root in self.roots:
            path = (root / name).resolve()
            if path.is_relative_to(root) and path.is_file():
                return path
        raise FileNotFoundError(name)

    def connect(self, socket):
        thread = socket.url.removeprefix("wss://desktop.invalid/ai-chat/webos-tools?thread=")
        if thread not in (THREAD, OTHER_THREAD):
            self.errors.append("unexpected socket")
            return socket.close()
        self.socket = socket

        def reply(message):
            item = json.loads(message)
            future = self.pending.get(item["id"])
            if not future or future.done():
                self.errors.append("unexpected command response")
            else:
                future.set_result(item)

        socket.on_message(reply)
        self.connections.put_nowait(thread)

    async def connected(self, thread):
        assert await asyncio.wait_for(self.connections.get(), 10) == thread

    async def call(self, action, request):
        self.sequence += 1
        key = f"{self.sequence:032x}"
        self.pending[key] = future = asyncio.get_running_loop().create_future()
        try:
            self.socket.send(
                json.dumps(
                    dict(
                        id=key,
                        thread=THREAD,
                        revision="1",
                        action=action,
                        request=request,
                        reviewGeneration=self.epoch,
                    )
                )
            )
            return await asyncio.wait_for(future, 35)
        finally:
            del self.pending[key]

    async def serve(self, route):
        request = route.request
        if not request.url.startswith(ORIGIN + "/"):
            self.errors.append("external request")
            return await route.abort()
        path = unquote(urlsplit(request.url).path)
        headers = {
            "Cross-Origin-Opener-Policy": "same-origin",
            "Cross-Origin-Embedder-Policy": "require-corp",
        }
        if path == "/":
            return await route.fulfill(body=HTML, content_type="text/html", headers=headers)
        if path == "/ai-chat/c/new":
            return await route.fulfill(body=COMPOSER, content_type="text/html", headers=headers)
        if path == "/ai-chat/webos-session":
            return await route.fulfill(status=204, headers={"X-WebOS-WordCraft": "2"})
        if path == "/ai-chat/webos-document-ticket":
            return await route.fulfill(json={})
        if path == "/ai-chat/webos-receipts":
            return await route.fulfill(json=[])
        if path == "/ai-chat/webos-rates":
            return await route.fulfill(json={})
        if path == "/ai-chat/api/agents/chat/abort":
            return await route.fulfill(json={})
        if path == "/ai-chat/api/agents/chat/Qwen" and request.method == "POST":
            assert request.post_data_json["conversationId"] == THREAD
            self.epoch += 1
            return await route.fulfill(
                json=dict(
                    status="started", conversationId=THREAD, streamId=THREAD, generationCreatedAt=self.epoch
                )
            )
        if (
            request.method != "GET"
            or ".." in path.split("/")
            or not (
                path.startswith(
                    ("/assets/desktop/", "/assets/terminal/arm64/", "/network/", "/storage/browser/")
                )
                or path == "/desktop-apps.js"
            )
        ):
            self.errors.append(path)
            return await route.abort()
        try:
            target = self.local(path[1:])
        except FileNotFoundError:
            print("Missing", path[:160])
            return await route.fulfill(status=404)
        mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if path.endswith("linux.erofs"):
            headers["Accept-Ranges"] = "bytes"
            bounds = re.fullmatch(r"bytes=(\d+)-(\d*)", request.headers.get("range", ""))
            if bounds:
                size = target.stat().st_size
                start = int(bounds[1])
                stop = min(size, int(bounds[2]) + 1) if bounds[2] else size
                headers["Content-Range"] = f"bytes {start}-{stop-1}/{size}"
                with target.open("rb") as image:
                    image.seek(start)
                    return await route.fulfill(
                        status=206, headers=headers, content_type=mime, body=image.read(stop - start)
                    )
        return await route.fulfill(path=target, content_type=mime, headers=headers)


async def replay(page, fixture):
    await page.goto(ORIGIN)
    await page.add_script_tag(url=ORIGIN + "/desktop-apps.js")
    css = fixture.local("style.css").read_text()
    await page.add_style_tag(
        content=css[css.index("/* Both chat hosts") : css.index(".chat-assistant-settings { color-scheme:")]
    )
    await page.add_script_tag(path=Path(__file__).with_name("assistant_ai_program_host.js"))
    await page.wait_for_function("state.ready.length===4 || state.errors.length", timeout=115000)
    assert not await page.evaluate("state.errors"), await page.evaluate("state")
    await fixture.connected(THREAD)
    chat = next(f for f in page.frames if f.url.endswith("/ai-chat/c/" + THREAD))
    menu = page.get_by_role("button", name="Sources and tools", exact=True)
    strip = page.locator(".chat-live-strip")
    arm = "terminal-arm64"
    notebook = "notebook"
    ids = {
        arm: {"terminal-send", "terminal-read"},
        notebook: {"notebook-read", "notebook-write", "notebook-run", "notebook-output"},
    }

    async def select(app):
        label = "terminal" if app == arm else "Python"
        choice = page.get_by_role("button", name=re.compile("^Allow " + label + " control"))
        if not await choice.is_visible() and await menu.is_visible():
            await menu.click()
        await choice.wait_for(timeout=110000)
        await choice.click()
        await strip.wait_for()
        await expect(strip).to_contain_text("Ready.")
        await expect(strip.get_by_role("button", name="Undo", exact=True)).to_have_count(0)
        print("Connected", app)

    async def submit(prompt):
        epoch = fixture.epoch + 1
        await chat.locator("textarea").fill(prompt)
        await chat.get_by_role("button", name="Send").click()
        await chat.wait_for_function("n=>window.receipt?.generationCreatedAt===n", arg=epoch)
        return f"{epoch:032x}"

    async def offer(app, prompt):
        turn = await submit(prompt)
        response = await fixture.call("list", dict(turn=turn))
        snapshot = response["result"] or {}
        commands = snapshot.get("commands", [])
        if not app:
            assert not any(c["appId"] in (*ids, "terminal") for c in commands)
            return
        assert response.get("reviewGeneration") == fixture.epoch, response
        assert snapshot.get("craftWrapper") == turn, snapshot
        assert all(snapshot[k] == 1 for k in ("programConsent", "craftConsent", "documentConsent"))
        offered = [commands[i] for i in snapshot["craftLive"]]
        assert {c["appId"] for c in offered} == {app}
        assert {c["id"] for c in offered} == ids[app]
        assert not any(c["appId"] in (*ids, "terminal") and c["appId"] != app for c in commands)
        assert {c["windowId"] for c in offered} == {"2" if app == arm else "3"}
        craft = fixture.craft
        items = craft.descriptors(snapshot, turn)
        assert craft.live_indices(snapshot, items) == set(snapshot["craftLive"])
        steps = craft.program_steps(prompt, app)
        assert len(steps) == 1, (prompt, steps)

        async def invoke(name, **args):
            index = next(i for i in snapshot["craftLive"] if commands[i]["id"] == name)
            request = dict(id=snapshot["id"], index=index, args=args, turn=turn)
            answer = await fixture.call("execute", request)
            if answer.get("result") and "error" not in answer["result"]:
                assert answer["reviewGeneration"] == fixture.epoch
                assert name == steps[0] and craft.program_args(name, args)
                assert craft.program_result(name, answer["result"])
            return answer["result"]

        return invoke

    async def stop():
        await strip.get_by_role("button", name="Stop", exact=True).click()
        await expect(strip).to_be_hidden()

    def rejected(value):
        return value is None or isinstance(value, dict) and "error" in value

    await offer(None, "Read the terminal screen.")
    print("No program commands without a grant")
    await select(arm)
    invoke = await offer(arm, "Run echo $((11*13)) in Terminal (ARM64).")

    async def send():
        return await invoke("terminal-send", text="echo $((11*13))")

    simultaneous = await asyncio.gather(send(), send())
    assert simultaneous.count({"status": "sent"}) == 1 and sum(map(rejected, simultaneous)) == 1, simultaneous
    assert rejected(await send())
    invoke = await offer(arm, "Read the terminal screen.")
    result = await invoke("terminal-read")
    assert result and result["text"].count("\n143\n") == 1, result
    print("ARM64 arithmetic and duplicate suppression passed")
    invoke = await offer(arm, "Type echo 999 in Terminal (ARM64).")
    single = await page.evaluate("desktop.singleApp")
    if single:
        await strip.get_by_role("button", name="View", exact=True).click()
    await page.locator('[data-app-id="terminal-arm64"] .terminal-input').focus()
    await page.keyboard.type("echo $((7*19))")
    await page.keyboard.press("Enter")
    if single:
        await page.get_by_role("button", name="Back to chat").click()
    await expect(strip).to_contain_text("in control")
    assert rejected(await invoke("terminal-send", text="echo 999"))
    invoke = await offer(arm, "Read the ARM64 terminal screen.")
    result = await invoke("terminal-read")
    assert result and "\n133\n" in result["text"] and "999" not in result["text"], result
    print("Manual takeover discarded pending input and a new request read the visible result")
    invoke = await offer(arm, "Type echo 998 in Terminal (ARM64).")
    await chat.evaluate("""() => fetch('/ai-chat/api/agents/chat/abort',{
        method:'POST',body:JSON.stringify(window.receipt)
    }).then(r=>r.json())""")
    assert rejected(await invoke("terminal-send", text="echo 998"))
    print("Cancelled generation blocked a delayed input")
    invoke = await offer(arm, "Run echo $((17*19)) in Terminal (ARM64).")
    await stop()
    assert rejected(await invoke("terminal-send", text="echo $((17*19))"))
    print("Stop after listing denied terminal input")
    await select(notebook)
    retired = await submit("Read my selected Python cell.")
    await stop()
    await select(notebook)
    stale = await fixture.call("list", dict(turn=retired))
    assert stale["result"]["craftExpired"] and not stale["result"]["commands"], stale
    print("Reselecting the same window did not revive the previous turn")
    invoke = await offer(notebook, "Read my selected Python cell.")
    result = await invoke("notebook-read")
    assert "source" in result and result["cell"] == 1, result
    invoke = await offer(notebook, "Write print(11*19) into the selected Python cell.")
    result = await invoke("notebook-write", source="print(11*19)")
    assert result == {"status": "changed", "cell": 1}, result
    assert rejected(await invoke("notebook-run"))
    invoke = await offer(notebook, "Run the selected Python cell.")
    result = await invoke("notebook-run")
    assert result and result["status"] == "completed", result
    invoke = await offer(notebook, "Read the selected Python cell output.")
    result = await invoke("notebook-output")
    assert result and result["text"] == "209\n", result
    print("Notebook read, edit, execution and text output passed")
    for thread in (OTHER_THREAD, THREAD):
        await chat.evaluate("thread=>history.replaceState({},'', '/ai-chat/c/'+thread)", thread)
        await fixture.connected(thread)
        await expect(strip).to_be_hidden()
    await offer(None, "Read my selected Python cell.")
    print("Switching conversations and returning did not restore control")
    await select(notebook)
    invoke = await offer(notebook, "Replace this cell with print(271).")
    await page.evaluate("policy={...policy,applications:false,revision:'2'}")
    assert rejected(await invoke("notebook-write", source="print(271)"))
    await page.evaluate("window.dispatchEvent(new Event('webos:assistant-tools-changed'))")
    await expect(strip).to_be_hidden()
    native = next(f for f in page.frames if "/apps/notebook/" in f.url)
    # A single-window phone may have no focused Jupyter widget while chat is in front.
    sources = await native.evaluate("""[...jupyterapp.shell.widgets('main')]
        .filter(w=>w.content?.activeCell).map(w=>w.content.activeCell.model.sharedModel.getSource())""")
    assert sources == ["print(11*19)"], sources
    print("Out-of-band revocation prevented a write and stopped live control")
    assert await page.evaluate("desktop.windows.slice(1,3).every(w=>w.ownerSub===owner)")
    assert await page.evaluate("!desktop.windows[3].ownerSub && state.ordinaryWrites===0")
    assert not await page.evaluate("window.codiDesktopCommands.list().some(c=>c.appId==='terminal')")
    assert not await page.evaluate("state.errors")
    print("Owner binding and regular Terminal exclusion passed")


async def main(options):
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            args=[
                "--disable-background-networking",
                "--disable-component-update",
                "--host-resolver-rules=MAP * ~NOTFOUND",
            ]
        )
        try:
            for width in options.width:
                print("Viewport", width)
                fixture = Fixture(options)
                context = await browser.new_context(
                    service_workers="block", viewport={"width": width, "height": 844 if width < 500 else 960}
                )
                await context.route("**/*", fixture.serve)
                await context.route_web_socket("**/*", fixture.connect)
                await context.add_init_script("""if(location.pathname.includes('/apps/notebook/'))
                    Object.defineProperty(navigator,'serviceWorker',{value:undefined})""")
                page = await context.new_page()
                page.on(
                    "pageerror", lambda error: (fixture.errors.append(str(error)), print("PAGE ERROR", error))
                )
                page.on("console", lambda m: print(m.type, m.text[:230]) if m.type == "error" else None)
                try:
                    await replay(page, fixture)
                    assert not fixture.errors, fixture.errors
                except Exception:
                    print("State", await page.evaluate("window.state"))
                    print("Body", (await page.locator("body").inner_text())[:1800])
                    print("Errors", fixture.errors[:8])
                    raise
                finally:
                    await context.close()
        finally:
            await browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--viewer", required=True, type=Path)
    parser.add_argument("--webos", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--overlay", type=Path)
    parser.add_argument("--width", type=int, nargs="+", default=[1480, 390])
    asyncio.run(main(parser.parse_args()))
