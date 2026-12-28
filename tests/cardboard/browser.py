"""Drive the actual desktop and the embedded app. No app modules or fake sign-ins."""

import json
import os
import secrets
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect

SIZES = {
    "desktop": (1440, 900),
    "laptop": (1280, 800),
    "half": (1440, 900),
    "tablet": (820, 1180),
    "phone": (390, 844),
}
FRAME = 'iframe[title="Cardboard Studio"]'
WINDOW = '.window:has(iframe[title="Cardboard Studio"])'
PASSWORD = "Lab7" + secrets.token_hex(7)  # Per-run synthetic identities on loopback only.


def write_result(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, default=str) + "\n")


def midpoint(locator, dx=0, dy=0):
    box = locator.bounding_box()
    return (box["x"] + box["width"] * (0.5 + dx), box["y"] + box["height"] * (0.5 + dy))


def operation(request):
    if request.url.endswith("/gateway/use"):
        return request.post_data_json.get("operation")


class Student:
    def __init__(self, pw, stack, folder, size="desktop", video=False, slow=0):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.size, self.stack = size, stack
        width, height = SIZES[size]
        self.touch = size in ("tablet", "phone")
        args = (
            ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"]
            if os.environ.get("CARDBOARD_SOFTWARE_WEBGL") == "1"
            else ["--enable-gpu", "--use-angle=gl"]
        )
        self.browser = pw.chromium.launch(
            args=[*args, "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"], slow_mo=slow
        )
        viewport = dict(width=width, height=height)
        self.metrics = dict(
            chromium=self.browser.version,
            viewport=viewport,
            touch=self.touch,
            appWindows=[],
            captures={},
            operations=[],
            faults=[],
            external=[],
            failed=[],
            errors=[],
            unexpected=[],
            warnings=[],
        )
        self.allowed = None
        # Use the desktop's existing preference to keep the unrelated guest radar offline.
        prefs = dict(
            cookies=[],
            origins=[
                dict(
                    origin=stack.origin,
                    localStorage=[dict(name="webos:guest-weather-maps-dismissed", value="1")],
                )
            ],
        )
        self.context = self.browser.new_context(
            viewport=viewport,
            has_touch=self.touch,
            storage_state=prefs,
            is_mobile=self.touch,
            accept_downloads=True,
            **(dict(record_video_dir=self.folder, record_video_size=viewport) if video else {}),
        )
        self.context.on("request", self.boundary)
        self.page = p = self.context.new_page()
        p.set_default_timeout(15000)
        self.cdp = self.context.new_cdp_session(p)
        p.on("pageerror", lambda e: self.metrics["errors"].append(str(e)[:200]))
        p.on("console", self.console)
        p.on("requestfailed", self.failed)
        p.on("response", self.response)
        p.on("crash", lambda: self.metrics["errors"].append("Page crashed"))
        self.origin = stack.origin
        self.ui = p.frame_locator(FRAME).last
        self.win = p.locator(WINDOW).last

    def boundary(self, request):
        url = request.url
        if not url.startswith((self.origin + "/", "blob:", "data:")):
            self.metrics["external"].append(urlparse(url).netloc)

    def console(self, msg):
        if msg.type == "error":
            resource = msg.text.startswith("Failed to load resource:")
            key = "faults" if resource and self.allowed else "errors"
            self.metrics[key].append(msg.text[:240])
        elif msg.type == "warning" and len(self.metrics["warnings"]) < 20:
            self.metrics["warnings"].append(msg.text[:200])

    def failed(self, request):
        name = operation(request) or urlparse(request.url).path
        key = "faults" if self.allowed and name in self.allowed else "failed"
        self.metrics[key].append([name, request.failure])

    def response(self, response):
        op = operation(response.request)
        code = response.status
        if op:
            self.metrics["operations"].append([op, code])
        if code == 200 and op in ("project-export", "project-preview"):
            h = response.headers
            self.metrics.setdefault("transport", []).append(
                [
                    op,
                    h.get("content-type"),
                    h.get("cache-control"),
                    h.get("content-length"),
                    h.get("x-codi-file-sha256"),
                ]
            )
            if h.get("content-type") != "application/octet-stream" or h.get("cache-control") != "no-store":
                self.metrics["errors"].append("Expected a private binary response")
        if code >= 400:
            name = op or urlparse(response.url).path
            key = "faults" if self.allowed and name in self.allowed else "unexpected"
            self.metrics[key].append([name, code])

    @contextmanager
    def faults(self, *names):
        assert not self.allowed
        self.allowed = set(names)
        try:
            yield
            self.page.wait_for_timeout(100)
        finally:
            self.allowed = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc:
            try:
                self.page.screenshot(path=self.folder / "failure.png", timeout=4000)
                if self.page.locator(FRAME).count():
                    print("App at failure:", self.ui.locator("body").inner_text(timeout=2000)[:800])
            except Exception:
                pass
        self.context.close()
        self.browser.close()
        write_result(self.folder / "traffic.json", self.metrics)
        if not exc:
            for key in ("external", "errors", "failed", "unexpected"):
                assert not self.metrics[key], (key, self.metrics[key][:6])

    def button(self, text):
        return self.page.get_by_role("button", name=text, exact=True)

    def click(self, loc):
        if self.touch:
            loc.tap()
        else:
            loc.click()

    def home(self, suffix=""):
        self.page.goto(self.origin + "/" + suffix)
        self.button("Applications").wait_for()

    def sign_in(self, who, register=False, *, load=True):
        self.who = who
        if load:
            self.home()
        self.click(self.button("Session: Anon"))
        action = "Register" if register else "Sign in"
        self.click(self.button(action))
        self.page.get_by_label("Username", exact=True).fill(who)
        self.page.get_by_label("Password", exact=True).fill(PASSWORD)
        if register:
            self.page.get_by_label("Confirm password").fill(PASSWORD)
        self.click(self.button(action))
        self.button("Session: " + who).wait_for()

    def sign_out(self):
        self.click(self.button("Session: " + self.who))
        self.click(self.button("Sign out"))
        self.button("Session: Anon").wait_for()
        expect(self.page.locator(FRAME)).to_have_count(0)

    def cad(self):
        self.click(self.button("Applications"))
        cad = self.page.get_by_role("menuitem", name="CAD", exact=True)
        if self.touch:
            cad.tap()
        else:
            cad.hover()
        self.page.get_by_role("menuitem", name="CADCraft", exact=True).wait_for()
        return self.page.get_by_role("menuitem", name="Cardboard Studio", exact=True)

    def launch(self, shot=None):
        item = self.cad()
        if shot:
            self.shot(shot)
        self.click(item)
        self.ready()
        if self.size == "half":
            start = midpoint(self.win.locator(".resize-handle"))
            width = self.win.bounding_box()["width"]
            self.drag(start, (start[0] + 690 - width, start[1]))
            self.page.wait_for_timeout(200)
            assert 610 < self.win.bounding_box()["width"] < 750
        box = self.page.locator(FRAME).last.bounding_box()
        assert self.win.get_attribute("data-app-id") in (None, "cardboard-studio")
        self.metrics["appWindows"].append(box)

    def ready(self):
        self.l("study-link").wait_for()
        self.settled()
        expect(self.l("new")).to_be_enabled()
        expect(self.l("starters")).to_be_hidden()
        expect(self.ui.locator("#shelf [data-study]")).to_have_count(0)
        expect(self.l("browse")).to_be_enabled()

    def library(self):
        self.hit("browse")
        self.l("starters").wait_for()
        self.settled()
        expect(self.l("personal")).to_be_hidden()
        expect(self.ui.locator("#architecture .study-pair")).to_have_count(5)
        expect(self.ui.locator("#architecture .model-card")).to_have_count(10)
        expect(self.ui.locator("#studies .model-card")).to_have_count(3)
        expect(self.l("studies")).to_be_hidden()
        self.l("architecture").evaluate(
            "grid => Promise.all([...grid.querySelectorAll('img')].map(i => i.decode()))"
        )

    def restart_desktop(self, name="Anon"):
        """Watch the normal status poll and session recovery without forcing navigation."""
        self.button("Session: " + name).wait_for()
        p = self.page

        def status(response):
            return urlparse(response.url).path == "/api/v1/desktop-status"

        prior = p.wait_for_event("response", predicate=status, timeout=15000)
        assert prior.status == 200
        old = prior.json()["epoch"]
        before = self.stack.process.pid
        with (
            p.expect_response(
                lambda response: urlparse(response.url).path == "/config.json", timeout=20000
            ) as policy,
            p.expect_response(status, timeout=15000) as next_status,
        ):
            after = self.stack.restart()
        assert before != after
        assert next_status.value.status == 200 and next_status.value.json()["epoch"] != old
        assert policy.value.status == 200 and not policy.value.finished()
        expect(p.locator("#desktop-recovery")).to_be_hidden(timeout=15000)
        expect(self.button("Session: " + name)).to_be_enabled()
        return before, after

    def settled(self):
        self.ui.locator("#app:not([inert])").wait_for()

    def close(self):
        old = self.page.locator(FRAME).count()
        self.click(self.win.get_by_role("button", name="Close", exact=True))
        expect(self.page.locator(FRAME)).to_have_count(old - 1)

    def shot(self, name, delay=270):
        if not name:
            return
        self.page.wait_for_timeout(delay)
        png = self.page.screenshot(path=self.folder / (name + ".png"))
        self.metrics["captures"][name] = sha256(png).hexdigest()

    def l(self, key):
        return self.ui.locator("#" + key)

    def hit(self, key):
        self.click(self.l(key))

    def tool(self, tool, height=None, sill=None):
        choice = self.ui.get_by_test_id("tool-" + tool)
        self.click(choice)
        expect(choice).to_have_attribute("aria-pressed", "true")
        if height is not None:
            self.l("height").fill(str(height))
        if sill is not None:
            self.l("sill").fill(str(sill))

    def cell(self, x, y):
        return self.ui.get_by_test_id(f"cell-{x}-{y}")

    def tab(self, target):
        self.click(self.ui.locator('button[data-page="' + target + '"]'))
        expect(self.l("studio")).to_have_attribute("data-page", target, timeout=20000)
        self.settled()

    def new(self, name, *, shot=None, **fields):
        self.hit("new")
        self.l("name").fill(name)
        for key, value in fields.items():
            if key == "tile":
                self.l(key).select_option(str(value))
            else:
                self.l(key).fill(str(value))
        self.shot(shot)
        self.hit("create")
        expect(self.l("project-title")).to_have_text(name)
        self.unsaved()

    def open(self, name):
        self.click(self.l("projects").get_by_text(name, exact=True))
        expect(self.l("project-title")).to_have_text(name)
        self.saved()

    def saved(self):
        self.settled()
        expect(self.l("save-status")).to_have_text("Saved", timeout=15000)

    def unsaved(self):
        self.settled()
        expect(self.l("save-status")).to_have_text("Unsaved")
        expect(self.l("save-button")).to_be_enabled()

    def save(self):
        self.hit("save-button")
        self.saved()
        expect(self.l("save-button")).to_be_disabled()

    def choose(self, choice, shot=None):
        dialog = self.page.get_by_test_id("cardboard-save-prompt")
        dialog.wait_for()
        self.shot(shot)
        self.click(dialog.get_by_role("button", name=choice, exact=True))
        expect(dialog).to_have_count(0)

    def prepare(self, shot=None):
        self.click(self.ui.locator("button[data-page=make]"))
        self.choose("Save", shot)
        expect(self.l("studio")).to_have_attribute("data-page", "make", timeout=20000)
        self.saved()

    def dispatch(self, name, *points):
        self.cdp.send(
            "Input.dispatchTouchEvent",
            dict(
                type="touch" + name, touchPoints=[dict(x=x, y=y, id=i + 1) for i, (x, y) in enumerate(points)]
            ),
        )

    def drag(self, a, b, steps=8, pace=0):
        if self.touch:
            self.dispatch("Start", a)
        else:
            self.page.mouse.move(*a)
            self.page.mouse.down()
        for i in range(1, steps + 1):
            point = tuple(l + (r - l) * i / steps for l, r in zip(a, b, strict=True))
            if self.touch:
                self.dispatch("Move", point)
            else:
                self.page.mouse.move(*point)
            if pace:
                self.page.wait_for_timeout(pace)
        if self.touch:
            self.dispatch("End")
        else:
            self.page.mouse.up()

    def stroke(self, a, b, **options):
        self.drag(midpoint(self.cell(*a)), midpoint(self.cell(*b)), **options)

    def rendered(self, canvas="viewer-canvas"):
        self.ui.locator(f"#{canvas}[data-render-version][data-piece-count]").wait_for()
        stats = self.l(canvas).evaluate("""el=>{
          const gl=el.getContext('webgl2');
          if (!gl || gl.isContextLost()) throw Error('No functioning WebGL2 context');
          return [gl.drawingBufferWidth,gl.drawingBufferHeight,
            Number(el.dataset.renderVersion),Number(el.dataset.pieceCount)];
        }""")
        assert min(stats) > 0, stats
        if "renderer" not in self.metrics:
            self.metrics["renderer"] = self.l(canvas).evaluate("""el=>{
                const gl=el.getContext('webgl2'), debug=gl.getExtension('WEBGL_debug_renderer_info');
                return gl.getParameter(debug?.UNMASKED_RENDERER_WEBGL ?? gl.RENDERER);
            }""")
        self.metrics.setdefault("webgl", []).append(stats)
        return stats

    def download(self, kind, prefix):
        target = self.folder / f"{prefix}.{kind}"
        with self.page.expect_download(timeout=45000) as captured:
            self.hit(kind)
        download = captured.value
        assert not download.failure(), download.failure()
        assert download.suggested_filename.endswith("." + kind)
        download.save_as(target)
        self.metrics.setdefault("downloads", {})[target.name] = {
            "suggested": download.suggested_filename,
            "sha256": sha256(target.read_bytes()).hexdigest(),
            "size": target.stat().st_size,
        }
        self.settled()
        return target

    def request(self, op, fields=None, binary=False, status=200, resource="cardboard-studio"):
        reply = self.page.evaluate(
            """async ([op,fields,binary,resource])=>{
            try {
              const {files}=await serverFileContext();
              const data=await files.request(op,{resource,...fields},null,binary);
              if(binary) {
                const hash=await crypto.subtle.digest('SHA-256',data.data);
                const hex=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('');
                return [200,{bytes:data.data.length,revision:data.acceptedRevision,sha256:data.sha256,hash:hex}];
              }
              return [200,data];
            } catch(e){return [e.status||0, String(e.message).slice(0,160)]}
        }""",
            [op, fields or {}, binary, resource],
        )
        assert reply[0] in ((status,) if isinstance(status, int) else status), (
            op,
            reply[0],
            str(reply[1])[:230],
        )
        if reply[0] == 200 and binary:
            assert reply[1]["hash"] == reply[1]["sha256"]
        return reply[1]
