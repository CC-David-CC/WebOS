"""Offline Chromium regression for the compiled Open WebUI and WordCraft.

Run with Python 3.11+, Playwright and a locally installed Chromium.
Use --help for the locations of the two static builds.
"""

import argparse
import asyncio
import hashlib
import json
import mimetypes
import os
import re
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import patch
from urllib.parse import urlsplit

from playwright.async_api import async_playwright, expect

DESKTOP = "https://desktop.invalid"
THREAD = "aaaaaaaa-1111-4222-8333-123456789abc"
FILE = "bbbbbbbb-1111-4222-8333-123456789abc"
AUTH = dict(
    id="00000000-1111-4222-8333-123456789abc",
    name="Fixture",
    role="user",
    email="reader@example.invalid",
    token="offline",
    created_at=1,
    profile_image_url="/static/favicon.png",
    permissions=dict(features={}, workspace={}, chat=dict(file_upload=True)),
)
MODEL = dict(
    id="local",
    name="Test model",
    owned_by="openai",
    object="model",
    info=dict(meta=dict(capabilities=dict(file_upload=True))),
)
NOTE = "Garden visitors\nThe gate code is IRIS-246.\n"
HTML = """<!doctype html><style>
body {display:flex;height:740px;margin:0}
.window {display:flex;flex-direction:column;width:520px}
.window-content {flex:1;min-height:0}
.window:last-child {width:800px}
</style><body></body>"""
# Synthetic launch handshake for an isolated, cross-origin renderer.
START = """<!doctype html><script>
const origin = "https://desktop.invalid";
window.addEventListener('message',e=>{
  if(e.origin!==origin || e.source!==parent || !e.data?.ticket) return;
  localStorage.webosOwner="00000000-1111-4222-8333-123456789abc";
  localStorage.token="offline";
  sessionStorage.webosParent=origin;
  location.replace("/");
});
parent.postMessage("open-webui-ready",origin);
</script>"""

# A large WASM response can exceed the DevTools channel limit. Reassemble
# chunks without changing the bytes. Compare against the on-disk SHA-256.
WASM = """{
const original = window.fetch;
window.fetch = async function(input,...args){
  const url=new URL(input?.url||input, location.href);
  if (url.origin!=='https://desktop.invalid'||!url.pathname.endsWith('.wasm'))
    return original(input,...args);
  const parts=[];
  for(let i=0;;i++){
    const response=await original('/wasm-part'+url.pathname+'/'+i);
    if(!response.ok) throw Error('Could not read the local WordCraft build');
    const part=await response.arrayBuffer();
    parts.push(part);
    if(part.byteLength<2097152)break;
  }
  const blob=new Blob(parts);
  const bytes=await crypto.subtle.digest('SHA-256',await blob.arrayBuffer());
  window.wasmHash=Array.from(new Uint8Array(bytes),n=>n.toString(16).padStart(2,'0')).join('');
  return new Response(blob,{headers:{'Content-Type':'application/wasm'}});
};
}"""


def local(roots, rel):
    for root in roots:
        path = (root / rel).resolve()
        if path.is_relative_to(root) and path.is_file():
            return path
    raise FileNotFoundError(rel)


class Fixture:
    """Stub Socket.IO and REST. Every browser request terminates here."""

    def __init__(self, options):
        self.roots = [p.resolve() for p in (options.overlay, options.viewer) if p]
        self.renderer = options.renderer.resolve()
        self.pending = {}
        self.sequence = 0
        self.posted = asyncio.Event()
        self.payload = None
        self.note = None
        self.digest = None

    def connect(self, socket):
        if urlsplit(socket.url).netloc != "chat.invalid":
            return socket.close()
        self.socket = socket

        def receive(message):
            if message.startswith("40"):
                socket.send('40{"sid":"tab"}')
            elif message.startswith("43"):
                key, answer = message[2:].split("[", 1)
                future = self.pending.get(key)
                if future and not future.done():
                    future.set_result(json.loads("[" + answer)[0])

        socket.on_message(receive)
        socket.send(
            "0"
            + json.dumps(
                dict(sid="test", upgrades=[], pingInterval=180000, pingTimeout=30000, maxPayload=1000000)
            )
        )

    def send(self, event, key=""):
        data = dict(chat_id=THREAD, message_id=self.payload["id"], data=event)
        self.socket.send("42" + key + json.dumps(["events", data]))

    async def call(self, event):
        self.sequence += 1
        key = str(self.sequence)
        self.pending[key] = answer = asyncio.get_running_loop().create_future()
        try:
            self.send(event, key)
            return await asyncio.wait_for(answer, 35)
        finally:
            del self.pending[key]

    def api(self, request, path):
        if path.startswith("/webos/receipts/"):
            return {"turns": []}
        if path == "/api/config":
            return dict(
                name="Open WebUI",
                version="1",
                default_locale="en-US",
                features=dict(enable_websocket=True),
                default_models="local",
                default_prompt_suggestions=[],
                oauth=dict(providers={}),
                permissions=AUTH["permissions"],
            )
        if path == "/api/v1/files/" and request.method == "POST":
            assert NOTE.encode() in request.post_data_buffer
            self.note = NOTE
            return dict(
                id=FILE,
                user_id=AUTH["id"],
                filename="garden.txt",
                meta=dict(name="garden.txt", size=len(NOTE), content_type="text/plain"),
                data=dict(status="completed"),
            )
        if path == f"/api/v1/files/{FILE}/process/status":
            return dict(status="completed")
        if path == "/api/chat/completions":
            self.finished = None
            self.payload = request.post_data_json
            self.posted.set()
            return dict(chat_id=THREAD, run_id="fixture")
        if path == "/api/v1/chats/" + THREAD and self.payload:
            user = self.payload["user_message"]
            mid = self.payload["id"]
            reply = dict(
                role="assistant",
                id=mid,
                parentId=user["id"],
                childrenIds=[],
                model="local",
                content=self.finished or "",
                done=bool(self.finished),
            )
            history = dict(messages={user["id"]: user, mid: reply}, currentId=mid)
            return dict(
                id=THREAD,
                user_id=AUTH["id"],
                title="Fixture",
                run_ids=[] if self.finished else ["fixture"],
                chat=dict(models=["local"], history=history),
            )
        return {
            "/api/v1/auths/": AUTH,
            "/api/version": dict(version="1"),
            "/api/models": dict(data=[MODEL]),
            "/api/v1/users/user/settings": dict(ui=dict(models=["local"], showChangelog=False)),
        }.get(path, [])

    async def route(self, route):
        url = urlsplit(route.request.url)
        path = url.path
        headers = {
            "Cross-Origin-Resource-Policy": "cross-origin",
            "Cross-Origin-Embedder-Policy": "require-corp",
        }
        if url.netloc == "chat.invalid":
            if path == "/webos/start":
                return await route.fulfill(body=START, content_type="text/html", headers=headers)
            if path.startswith(("/api/", "/webos/receipts/")):
                return await route.fulfill(json=self.api(route.request, path), headers=headers)
            rel = "index.html" if path == "/" or path.startswith("/c/") else path.lstrip("/")
            roots = [self.renderer]
        elif url.netloc == "desktop.invalid" and route.request.method == "GET":
            if path == "/":
                return await route.fulfill(body=HTML, content_type="text/html")
            roots = self.roots
            rel = path.lstrip("/")
            if rel.startswith("wasm-part/wordcraft/"):
                name, index = rel.removeprefix("wasm-part/").rsplit("/", 1)
                assert name.endswith(".wasm")
                with local(roots, name).open("rb") as handle:
                    if index == "0":
                        self.digest = hashlib.file_digest(handle, "sha256").hexdigest()
                    handle.seek(int(index) * 2097152)
                    return await route.fulfill(
                        body=handle.read(2097152), content_type="application/octet-stream"
                    )
            if rel == "wordcraft/index.html":
                html = re.sub(r'<link rel="preload"[^>]+[.]wasm"[^>]*>', "", local(roots, rel).read_text())
                return await route.fulfill(body=html, content_type="text/html; charset=utf-8")
            if (
                not rel.startswith(("assets/desktop/", "network/", "wordcraft/"))
                and rel != "desktop-apps.js"
            ):
                return await route.abort()
        else:
            return await route.abort()
        try:
            target = local(roots, rel)
        except FileNotFoundError:
            return await route.fulfill(status=404, headers=headers)
        return await route.fulfill(
            path=target,
            content_type=mimetypes.guess_type(rel)[0] or "application/octet-stream",
            headers=headers,
        )


async def replay(page, fixture):
    from open_webui.utils.webos_commands import open_commands
    from open_webui.utils.webos_graphics import Review

    await page.goto(DESKTOP + "/")
    await page.add_script_tag(url=DESKTOP + "/desktop-apps.js")
    # The two-window fixture needs the chat rules without the rest of the shell layout.
    css = local(fixture.roots, "style.css").read_text()
    await page.add_style_tag(
        content=css[css.index("/* Both chat hosts") : css.index(".chat-assistant-settings { color-scheme:")]
    )
    await page.add_script_tag(path=Path(__file__).with_name("assistant_wordcraft_host.js"))
    await page.wait_for_function("state.ready.length===2 || state.errors.length", timeout=120000)
    assert not await page.evaluate("state.errors"), await page.evaluate("state")
    chat = next(f for f in page.frames if f.url.startswith("https://chat.invalid/"))
    native = next(f for f in page.frames if "/wordcraft/" in f.url)
    assert fixture.digest and await native.evaluate("window.wasmHash") == fixture.digest

    async def submit(prompt):
        fixture.posted.clear()
        await chat.locator("#chat-input").click()
        await page.keyboard.type(prompt)
        await chat.locator("#send-message-button").click()
        await asyncio.wait_for(fixture.posted.wait(), 10)
        await chat.wait_for_url("**/c/" + THREAD)
        print("Submitted", prompt)
        return fixture.payload

    async def finish(text):
        fixture.finished = text
        fixture.send(dict(type="chat:completion", data=dict(content=text, done=True)))
        await chat.get_by_text(text, exact=False).first.wait_for()
        # A real completed run goes idle. Queued prompts have no live permission.
        fixture.send(dict(type="chat:active", data=dict(active=False)))
        await expect(chat.get_by_role("button", name="Stop", exact=True)).to_have_count(0)

    await submit("Hello")
    await finish("Offline greeting")
    menu = page.get_by_role("button", name="Sources and tools", exact=True)
    await menu.click()
    await page.get_by_role("button", name="Add a document", exact=True).click()
    dialog = chat.get_by_role("dialog", name="Add a document")
    await dialog.wait_for()
    await dialog.locator("input").set_input_files(
        dict(name="garden.txt", mimeType="text/plain", buffer=NOTE.encode())
    )
    draft = page.get_by_text("In draft", exact=True)
    await draft.wait_for(state="attached")
    if not await draft.is_visible():
        await menu.click()
    await draft.wait_for()
    await page.locator(".chat-live-choice button").click()
    strip = page.locator(".chat-live-strip")
    await strip.wait_for()

    # Simulate saved ownership and extracted source metadata. Use the real
    # broker to filter the live window and validate every operation.
    async def offer(prompt, *, reselect_before_list=False):
        body = await submit(prompt)
        assert body["chat_id"] == THREAD and body["session_id"] == "tab"
        assert not body.get("queue")
        assert fixture.note == NOTE

        async def selected():
            return fixture.payload is body and chat.url.endswith("/c/" + THREAD)

        review = Review(fixture.call, selected, "tab")
        review.source_ids = frozenset([FILE])
        review.instruction = body["user_message"]["content"]
        if reselect_before_list:
            await strip.get_by_role("button", name="Stop", exact=True).click()
            await expect(strip).to_be_hidden()
            if not await page.locator(".chat-live-choice button").is_visible():
                await menu.click()
            await page.locator(".chat-live-choice button").click()
            await strip.wait_for()
        tools = await open_commands(fixture.call, "tab", review=review, confirm=True)
        if reselect_before_list:
            assert review.craft_mode == "blocked" and not tools
            return tools
        assert review.live_craft and review.instruction == prompt
        return tools

    async def invoke(tools, name, **arguments):
        command = tools["webos_wordcraft_" + name]["callable"]
        review, index, args = command.editor_review(arguments)
        assert await review.approve(index, args, "fixture")
        return json.loads(await command(**arguments))

    tools = await offer(
        "Using the attached note, insert the gate code at the cursor in WordCraft and verify it."
    )
    assert any(f.get("id") == FILE for f in fixture.payload.get("files", []))
    assert set(tools) == {"webos_wordcraft_read_document", "webos_wordcraft_insert_text"}
    code = re.search(r"gate code is ([A-Z]+-[0-9]+)", fixture.note).group(1)
    assert (await invoke(tools, "read_document", scope="body"))["text"] == ""
    await expect(strip).to_contain_text("Step 1")
    assert (await invoke(tools, "insert_text", mode="at-cursor", text=code))["status"] == "inserted"
    await expect(strip).to_contain_text("Step 2")
    assert (await invoke(tools, "read_document", scope="body"))["text"] == code
    await expect(strip).to_contain_text("Step 3")
    await finish("Verified " + code)
    for action, status in [("Undo", "Undid"), ("Redo", "Redid")]:
        await strip.get_by_role("button", name=action, exact=True).click()
        await expect(strip).to_contain_text(status, timeout=20000)

    tools = await offer("Read the WordCraft document and check its contents.")
    assert set(tools) == {"webos_wordcraft_read_document"}
    assert (await invoke(tools, "read_document", scope="body"))["text"] == code
    await native.locator("canvas").first.focus()
    await page.keyboard.type("!")
    await expect(strip).to_contain_text("in control")
    await finish("Manual editing took over.")
    await offer("Insert a comma in WordCraft.", reselect_before_list=True)
    await finish("The previous request stopped before the editor list arrived.")
    tools = await offer("Insert a period at the cursor in WordCraft.")
    await strip.get_by_role("button", name="Stop", exact=True).click()
    await expect(strip).to_be_hidden()
    # Stop must invalidate the outstanding listing before a tool is dispatched.
    stale = await tools["webos_wordcraft_insert_text"]["callable"](mode="at-cursor", text=".")
    assert "error" in json.loads(stale)
    value = await native.evaluate("""async()=> (await wordcraft.request('engine.execute',
       {command:'document.text',params:{story:'body'}})).text""")
    assert value == code + "!", value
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
                fixture = Fixture(options)
                context = await browser.new_context(
                    viewport={"width": 1340, "height": 760}, service_workers="block"
                )
                await context.route("**/*", fixture.route)
                await context.route_web_socket("**/*", fixture.connect)
                await context.add_init_script(WASM)
                page = await context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.set_default_timeout(20000)
                await replay(page, fixture)
                assert not errors, errors
                print("PASS source, native WordCraft edit, verification, history, takeover and Stop")
            finally:
                await browser.close()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable all test assertions.")
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--viewer", type=Path, required=True, help="Assembled Desktop static root with the WordCraft engine"
    )
    parser.add_argument("--overlay", type=Path, help="Optional sparse Desktop overlay in the same layout")
    parser.add_argument(
        "--webui",
        type=Path,
        default=root / "apps/open-webui",
        help="Open WebUI checkout (default apps/open-webui)",
    )
    parser.add_argument("--renderer", type=Path, help="Compiled Open WebUI renderer (default WEBUI/build)")
    args = parser.parse_args()
    args.renderer = args.renderer or args.webui / "build"
    asyncio.run(main(args))
