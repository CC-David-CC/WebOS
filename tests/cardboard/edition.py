"""Two browser origins on loopback, with the actual edition, gateway and schemas."""

import argparse
import contextlib
import json
import os
import secrets
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
import preview
from stack import Stack
from verify_exports import verify_kit


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("backend", "viewer", "work", "python", "cli"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument(
        "--app", type=Path, default=Path(__file__).resolve().parents[2] / "apps/cardboard-studio"
    )
    parser.add_argument("--graphics", choices=preview.MODES, help="exercise desktop preview fallback")
    parser.add_argument("--phone", action="store_true")
    parser.add_argument("--port", default=18482, type=int)
    return parser.parse_args()


def on_response(response):
    path = urlsplit(response.url).path
    if path == "/api/v1/guest-network/status":
        errors.append(["unexpected guest network request", path])
    if response.status >= 400:
        errors.append(["http", path[:181], response.status])
    if path.endswith("/gateway/use"):
        op = response.request.post_data_json
        traffic.append([op.get("resource"), op.get("operation"), response.status])


def wire(p):
    p.set_default_timeout(22000)
    p.on("response", on_response)
    p.on("requestfailed", lambda r: errors.append(["failed", urlsplit(r.url).path[:98], r.failure]))
    p.on(
        "request",
        lambda r: (
            errors.append(["external", urlsplit(r.url).hostname])
            if urlsplit(r.url).scheme in ("http", "https")
            and urlsplit(r.url).netloc not in (urlsplit(origin).netloc, urlsplit(wrapper).netloc)
            else None
        ),
    )
    p.on("pageerror", lambda e: errors.append(["error", str(e)[:160]]))
    p.on("console", lambda m: errors.append([m.type, m.text[:164]]) if m.type == "error" else None)


def shot(page, name):
    page.screenshot(path=out / (name + ".png"))


def signin(desktop, signup=False):
    desktop.get_by_label("Username", exact=True).wait_for()
    if signup:
        desktop.get_by_role("button", name="Register", exact=True).click()
    desktop.get_by_label("Username", exact=True).fill(who)
    desktop.get_by_label("Password", exact=True).fill(password)
    if signup:
        desktop.get_by_label("Confirm password").fill(password)
    desktop.locator("form").get_by_role(
        "button", name="Register" if signup else "Sign in", exact=True
    ).click()
    if phone and not hasattr(desktop, "goto"):
        app(desktop)
    else:
        desktop.get_by_role("button", name="Session: " + who, exact=True).wait_for(timeout=22000)


def app(d):
    ui = d.frame_locator('iframe[title="Cardboard Studio"]').first
    expect(ui.locator("#new")).to_be_enabled(timeout=19000)
    return ui


def open_full(p):
    p.goto(origin + "/")
    p.get_by_role("button", name="Applications").wait_for()
    try:
        p.get_by_role("button", name="Session: " + who, exact=True).wait_for(timeout=4500)
        print("same remembered login", flush=True)
    except Exception:
        p.locator("button.account").click()
        p.get_by_role("button", name="Sign in", exact=True).click()
        signin(p)
        print("same credentials, signed in again", flush=True)
    p.get_by_role("button", name="Applications").click()
    cad = p.get_by_role("menuitem", name="CAD", exact=True)
    if phone:
        cad.tap()
    else:
        cad.hover()
    cb = p.get_by_role("menuitem", name="Cardboard Studio", exact=True)
    cb.wait_for()
    shot(p, "full-menu")
    cb.click()
    return app(p)


def file_roundtrip(p, ui, cells):
    d = p.frame_locator('iframe[title="Cardboard desktop"]')
    folder = d.get_by_role("button", name="Open folder Documents", exact=True)
    name = "Workshop-" + secrets.token_hex(4)

    def saveas(ext):
        ui.locator("#export-format").select_option(ext)
        ui.locator("#save-export").click()
        folder.click()
        d.get_by_role("button", name="Use this folder").click()
        prompt = d.locator("dialog[open]").filter(has_text="Save a new file")
        prompt.locator("input").fill(name)
        prompt.get_by_role("button", name="Save", exact=True).click()
        expect(ui.locator("#download-status")).to_have_text(
            "Saved in Files · /Documents/" + name + "." + ext, timeout=26000
        )
        print("Saved", ext, "in Files", flush=True)

    for ext in ["pdf", "ai", "zip"]:
        saveas(ext)
    shot(p, "save-to-files")
    ui.locator("#home").click()
    ui.locator("#import-files").click()
    folder.click()
    d.get_by_role("button", name="Choose file " + name + ".zip", exact=True).click()
    expect(ui.locator("#save-status")).to_have_text("Unsaved", timeout=21000)
    expect(ui.locator("#tile-total")).to_have_text(str(cells))
    expect(ui.locator("#project-title")).to_have_text(title + " 2")
    print("Imported new private copy from Files", flush=True)
    ui.locator("#save-button").click()
    expect(ui.locator("#save-status")).to_have_text("Saved")
    ui.locator("button[data-page=make]").click()
    expect(ui.locator("#edition-name")).to_have_text("Draft · r1")
    expect(ui.locator("#approved")).to_be_hidden()
    with p.expect_download(timeout=22000) as download:
        ui.locator("#zip").click()
    download.value.save_as(out / "imported.zip")
    with ZipFile(out / "imported.zip") as z:
        doc = json.loads(z.read("project.json"))
        assert doc["name"] == title + " 2"
    with ZipFile(out / "kit.zip") as z:
        old = json.loads(z.read("project.json"))
        assert doc == dict(old, name=title + " 2")
        (out / "project.json").write_bytes(z.read("project.json"))
    verify_kit(out / "imported.zip", doc, 1, "draft", args.cli.resolve(strict=True))
    print("Imported design made an independent, validated draft kit", flush=True)
    ui.locator("#home").click()
    with p.expect_file_chooser() as event:
        ui.locator("#import-device").click()
    event.value.set_files(
        {"name": "wrong.json", "mimeType": "application/json", "buffer": b'{"approved":true}'}
    )
    expect(ui.locator("#notice")).to_contain_text("valid design")
    expect(ui.locator("#shelf")).to_be_visible()
    print("Invalid device input refused", flush=True)
    with p.expect_file_chooser() as event:
        ui.locator("#import-device").click()
    event.value.set_files(out / "project.json")
    expect(ui.locator("#save-status")).to_have_text("Unsaved")
    expect(ui.locator("#tile-total")).to_have_text(str(cells))
    expect(ui.locator("#project-title")).to_have_text(title + " 3")
    ui.locator("#home").click()
    d.get_by_test_id("cardboard-save-prompt").get_by_role("button", name="Discard", exact=True).click()
    expect(ui.locator("#projects").get_by_text(title + " 3", exact=True)).to_have_count(0)
    print("Device project.json opened, discarded without writes", flush=True)


def design(p, ui):
    ui.locator("#new").click()
    ui.locator("#name").fill(title)
    ui.locator("#create").click()
    if phone:
        for x, y in [(1, 2), (2, 2), (3, 2), (3, 3), (4, 3)]:
            ui.get_by_test_id(f"cell-{x}-{y}").tap()
        cells = 5
    else:
        ui.get_by_test_id("tool-outline").click()
        ui.locator("#height").fill("3")
        a = ui.get_by_test_id("cell-1-2")
        b = ui.get_by_test_id("cell-8-9")
        a.hover()
        p.mouse.down()
        b.hover()
        p.mouse.up()
        expect(ui.locator("#tile-total")).to_have_text("84")
        ui.get_by_test_id("tool-door").click()
        ui.locator("#height").fill("2")
        ui.get_by_test_id("cell-4-2").click()
        cells = 82
    expect(ui.locator("#tile-total")).to_have_text(str(cells))
    if args.graphics:
        preview.check(ui, args.graphics, cells)
    ui.locator("#save-button").click()
    expect(ui.locator("#save-status")).to_have_text("Saved", timeout=16000)
    shot(p, "design")
    ui.locator("button[data-page=make]").click()
    expect(ui.locator("#edition-name")).to_have_text("Draft · r1")
    ui.locator("#approve").click()
    expect(ui.locator("#edition-name")).to_have_text("Approved · r1")
    shot(p, "make")
    ui.locator("#preview-plans").click()
    expect(ui.locator("#plans canvas").first).to_be_visible(timeout=26000)
    expect(ui.get_by_role("button", name="Close PDF preview")).to_be_focused()
    shot(p, "preview")
    ui.get_by_role("button", name="Close PDF preview").click()
    for ext in ["pdf", "ai", "zip"]:
        with p.expect_download(timeout=22000) as download:
            ui.locator("#" + ext).click()
        name = out / ("kit." + ext)
        download.value.save_as(name)
        print(ext, name.stat().st_size, flush=True)
    with ZipFile(out / "kit.zip") as z:
        doc = json.loads(z.read("project.json"))
        assert doc["name"] == title and sum(len(c) for c in doc["layers"].values()) == cells
        assert z.read("plans.pdf") == (out / "kit.pdf").read_bytes()
        assert z.read("laser/sheet-01.ai") == (out / "kit.ai").read_bytes()
    result = verify_kit(out / "kit.zip", doc, 1, "approved", args.cli.resolve(strict=True))
    (out / "checked.json").write_text(json.dumps(result, indent=2))
    print(
        "Verified kit",
        cells,
        "cells",
        result["pieces"],
        "parts",
        result["paper"]["pages"],
        "pages",
        flush=True,
    )
    file_roundtrip(p, ui, cells)
    expect(ui.locator("#projects img").first).to_be_visible()
    return cells


def card(p, ui, cells):
    ui.locator("#projects").get_by_text(title, exact=True).click()
    expect(ui.locator("#tile-total")).to_have_text(str(cells))
    shot(p, "full-reopen")
    ui.get_by_test_id("cell-2-4").click()
    ui.locator("#save-button").click()
    expect(ui.locator("#save-status")).to_have_text("Saved")
    ui.locator("button[data-page=make]").click()
    expect(ui.locator("#edition-name")).to_have_text("Draft · r2")
    ui.locator("#approved").click()
    expect(ui.locator("#edition-name")).to_have_text("Approved · r1")
    print("The full desktop opened the same r1 and saved a draft r2", flush=True)


def compact(p, first):
    p.goto(wrapper + "/")
    d = p.frame_locator('iframe[title="Cardboard desktop"]')
    if first or not phone:
        d.get_by_role("button", name="Applications").wait_for()
    if first:
        d.locator("form").get_by_label("Username", exact=True).wait_for()
        shot(p, "signin")
        signin(d, True)
    ui = app(d)
    assert urlsplit(p.url).netloc == urlsplit(wrapper).netloc
    p.wait_for_timeout(320)
    panel = d.get_by_role("button", name="Applications")
    if phone:
        d.locator('.window[data-app-id="cardboard-studio"] .window-controls').get_by_role(
            "button", name="Close", exact=True
        ).tap()
        d.get_by_role("button", name="Session: " + who, exact=True).wait_for()
    panel.click()
    entries = d.get_by_role("menuitem")
    expect(entries).to_have_count(4)
    names = entries.all_inner_texts()
    print("Compact menu", names, flush=True)
    assert all(
        any(k in n for n in names) for k in ("Cardboard Studio", "Files", "VectorCraft", "Account Management")
    )
    shot(p, "menu")
    if phone:
        d.get_by_role("menuitem", name="Cardboard Studio", exact=True).tap()
    else:
        panel.click()
    expect(ui.locator("#new")).to_be_enabled()
    return d, ui


def menu_tools(p, d):
    for appid, appname in [
        ("files", "Files"),
        ("account-management", "Account Management"),
        ("vectorcraft", "VectorCraft"),
    ]:
        print("Opening", appname, flush=True)
        d.get_by_role("button", name="Applications").click()
        d.get_by_role("menuitem", name=appname, exact=True).click()
        if appid == "vectorcraft" and args.graphics == "blocked":
            notice = d.get_by_role("dialog", name="VectorCraft needs WebGL 2")
            expect(notice).to_contain_text("export the PDF, AI or ZIP")
            expect(d.locator('.window[data-app-id="vectorcraft"]')).to_have_count(0)
            notice.get_by_role("button", name="Back to Cardboard").click()
            expect(notice).to_have_count(0)
            expect(app(d).locator("#project-title")).to_have_text(title)
            d.get_by_role("button", name="Applications").click()
            d.get_by_role("menuitem", name="VectorCraft", exact=True).click()
            notice.get_by_role("button", name="Open Files").click()
            expect(notice).to_have_count(0)
            print("VectorCraft unavailable. Verified Cardboard and Files alternatives", flush=True)
            appid, appname = "files", "Files"
        win = d.locator('.window[data-app-id="' + appid + '"].focused')
        win.wait_for(timeout=24000)
        win.locator(".window-content").wait_for(timeout=36000)
        p.wait_for_timeout(1000)
        if appid == "vectorcraft":
            vec = win.frame_locator("iframe").first
            vec.locator("canvas").first.wait_for(timeout=74000)
            v = next(f for f in p.frames if urlsplit(f.url).path == "/vectorcraft/index.html")
            assert v.evaluate("crossOriginIsolated")
            v.locator("canvas").first.click(position={"x": 240, "y": 230})
            p.keyboard.press("Control+o")
            chooser = d.locator("dialog[open]")
            chooser.wait_for(timeout=15000)
            print("Account editor opened the project picker", flush=True)
            chooser.get_by_role("button", name="Cancel", exact=True).click()
            expect(chooser).to_have_count(0)
        elif appid == "account-management":
            end = time.monotonic() + 30
            while not any(a[:3] == ["account-management", "self", 200] for a in traffic):
                assert time.monotonic() < end, "No account-management receipt"
                p.wait_for_timeout(265)
            print("Account details loaded", flush=True)
        elif appid == "files":
            win.get_by_role("button", name="Upload", exact=True).first.wait_for()
        shot(p, "opened-" + appid)
        win.locator(".window-controls").get_by_role("button", name="Close", exact=True).first.click()
        expect(win).to_have_count(0, timeout=15000)
        print("Open + close success", appname, flush=True)


def run_check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            args=[
                *preview.flags(args.graphics),
                "--disable-dev-shm-usage",
                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
            ]
        )
        ctx = browser.new_context(
            accept_downloads=True,
            viewport={"width": 390, "height": 844} if phone else {"width": 1440, "height": 910},
            has_touch=phone,
            is_mobile=phone,
        )
        preview.restrict(ctx, args.graphics)
        p = ctx.new_page()
        wire(p)
        try:
            d, ui = compact(p, True)
            cells = design(p, ui)
            p.wait_for_timeout(750)
            ui = open_full(p)
            card(p, ui, cells)
            p.wait_for_timeout(900)
            d, ui = compact(p, False)
            ui.locator("#projects").get_by_text(title, exact=True).click()
            expect(ui.locator("#tile-total")).to_have_text(str(cells + 1))
            shot(p, "compact-reopen")
            print("r2 visible on Cardboard desktop", flush=True)
            if not phone:
                menu_tools(p, d)
            if phone:
                d.locator('.window[data-app-id="cardboard-studio"] .window-controls').get_by_role(
                    "button", name="Minimize", exact=True
                ).tap()
                d.get_by_role("button", name="Applications").wait_for()
            d.get_by_role("button", name="Session: " + who, exact=True).click()
            expect(d.get_by_text("Guest networking", exact=False)).to_have_count(0)
            d.get_by_role("button", name="Sign out", exact=True).click()
            d.get_by_role("button", name="Session: Anon", exact=True).wait_for()
            expect(d.locator('iframe[title="Cardboard Studio"]')).to_have_count(0)
            p.wait_for_load_state("networkidle")
            p.reload()
            p.frame_locator('iframe[title="Cardboard desktop"]').locator("form").get_by_label(
                "Username", exact=True
            ).wait_for()
            print("Signed out and reloaded without restoring a private project", flush=True)
            assert not errors, errors[:5]
        except BaseException:
            with contextlib.suppress(Exception):
                shot(p, "failed")
                print("last operations", traffic[-5:], "errors", errors[:6])
                for f in p.frames:
                    print(
                        urlsplit(f.url).netloc,
                        urlsplit(f.url).path[:83],
                        (f.locator("body").inner_text(timeout=1500)[:216])
                        .replace(who, "test")
                        .replace(password, "..."),
                    )
            raise
        finally:
            (out / "traffic.json").write_text(json.dumps(dict(ops=traffic, errors=errors), indent=2))
            ctx.close()
            browser.close()
    print("PASS", out.name, flush=True)


@contextmanager
def temporary():
    global origin, wrapper
    port = args.port
    st = Stack(
        args.backend, args.viewer, out / "stack", port=port, python=args.python.absolute(), management=True
    )
    origin = st.origin
    wrapper = f"http://127.0.0.1:{port + 1}"

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            name = "shell.css" if self.path == "/shell.css" else "index.html"
            data = (C / "shell" / name).read_bytes().replace(b"https://ksu.codes", origin.encode())
            self.send_response(200)
            self.send_header(
                "Content-type", "text/css" if name == "shell.css" else "text/html; charset=utf-8"
            )
            self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
            self.send_header("Cross-Origin-Opener-Policy", "same-origin")
            self.send_header(
                "Permissions-Policy", f'cross-origin-isolated=(self "{origin}"), fullscreen=(self "{origin}")'
            )
            self.send_header(
                "Content-Security-Policy",
                f"default-src 'none'; frame-src {origin}/cardboard.html; style-src 'self'; img-src data:; frame-ancestors 'none'; form-action 'none'",
            )
            self.end_headers()
            self.wfile.write(data)

    with st.running(), ThreadingHTTPServer(("127.0.0.1", port + 1), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield
        finally:
            server.shutdown()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled")
    os.umask(0o077)
    args = options()
    if args.graphics and args.phone:
        raise SystemExit("Use a desktop viewport for --graphics checks")
    if not 1024 <= args.port < 65535:
        raise SystemExit("Choose two adjacent unprivileged loopback ports")
    C = args.app.resolve(strict=True)
    out = args.work.resolve()
    out.mkdir(exist_ok=False, mode=0o700, parents=True)
    phone = args.phone
    who = "cbwork" + secrets.token_hex(4)
    password = "Qa7" + secrets.token_hex(8)
    title = "Pavilion " + secrets.token_hex(3)
    errors = []
    traffic = []
    with temporary():
        run_check()
