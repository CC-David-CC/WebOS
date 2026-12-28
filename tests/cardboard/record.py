"""One continuous browser capture of the signed desktop. No cuts or synthetic app state."""

import re
import subprocess
import time
from hashlib import sha256
from pathlib import Path

import imageio_ffmpeg
from browser import PASSWORD, Student, midpoint, operation, write_result
from journey import build_pavilion, build_terrain, prepare
from playwright.sync_api import expect
from projects import PAVILION, TERRAIN, pavilion, terrain, verify_project
from verify_exports import verify_kit

# Playwright screencasts omit the system cursor. Show only the live mouse
# position in the recording. This element cannot receive input, change an
# editor action or cover a control label with an opaque fill.
POINTER = """
(()=>{
  const dot=document.createElement('span');
  dot.setAttribute('aria-hidden','true');
  dot.style.cssText='position:fixed;z-index:2147483647;display:none;width:21px;height:21px;'+
    'pointer-events:none;border-radius:50%;border:2px solid #0a322b;box-shadow:0 0 0 1.6px white;'+
    'box-sizing:border-box;background:#ffcb3630;transform:translate(-50%,-50%)';
  const move=e=>{
    if(e.pointerType!=='mouse'||!e.isTrusted)return;
    const owner=e.target.closest?.('dialog:modal') || document.documentElement;
    if(dot.parentElement!==owner)owner.append(dot);
    dot.style.left=e.clientX+'px';
    dot.style.top=e.clientY+'px';
    dot.style.display='block';
  };
  addEventListener('pointermove',move,true);
  addEventListener('pointerdown',e=>{
    move(e);
    dot.style.background='#ffbd3180';
    setTimeout(()=>dot.style.background='#ffcb3630',280);
  },true);
  addEventListener('pointerout',e=>{
    if(!e.relatedTarget || e.relatedTarget.tagName==='IFRAME')dot.style.display='none';
  },true);
  addEventListener('blur',()=>dot.style.display='none');
})();
"""


class Presenter(Student):
    def __init__(self, pw, stack, folder, pace=1):
        self.started = time.monotonic()
        super().__init__(pw, stack, folder, "desktop", video=True)
        self.page.add_init_script(POINTER)
        self.pace = pace
        self.chapters = []
        self.events = []
        self.started = time.monotonic()

    def pause(self, ms):
        self.page.wait_for_timeout(ms * self.pace)

    def mark(self, action, label):
        # Timeline for optional instructional captions. Do not record
        # form values, keys, browser state or credentials.
        self.events.append(
            {"seconds": round(time.monotonic() - self.started, 2), "action": action, "label": label}
        )

    def hit(self, key):
        self.mark("control", key)
        super().hit(key)

    def tab(self, target):
        self.mark("page", target)
        super().tab(target)

    def chapter(self, name):
        when = round(time.monotonic() - self.started, 2)
        print("Recording", when, name, flush=True)
        self.chapters.append({"seconds": when, "name": name})
        self.pause(550)

    def point(self, loc):
        loc.wait_for(state="visible")
        loc.scroll_into_view_if_needed()
        self.page.mouse.move(*midpoint(loc), steps=max(1, int(self.pace * 9)))
        self.pause(150)

    def click(self, loc):
        self.point(loc)
        loc.click()
        self.pause(355)

    def type_text(self, loc, value):
        self.point(loc)
        loc.select_text()
        loc.press_sequentially(str(value), delay=78 * self.pace)
        self.pause(400)

    def sign_student(self, who, load=True):
        self.who = who
        if load:
            self.home()
        self.click(self.button("Session: Anon"))
        self.click(self.button("Sign in"))
        self.type_text(self.page.get_by_label("Username", exact=True), who)
        password = self.page.get_by_label("Password", exact=True)
        assert password.get_attribute("type") == "password"
        password.fill(PASSWORD)
        self.pause(500)
        self.click(self.button("Sign in"))
        self.button("Session: " + who).wait_for()
        self.pause(650)

    def new(self, name, *, shot=None, **fields):
        self.hit("new")
        self.type_text(self.l("name"), name)
        for key, value in fields.items():
            self.type_text(self.l(key), value)
        self.shot(shot or "terrain-settings")
        self.hit("create")
        expect(self.l("project-title")).to_have_text(name)
        self.unsaved()

    def tool(self, tool, height=None, sill=None):
        self.mark("tool", tool)
        super().tool(tool)
        for key, val in [("height", height), ("sill", sill)]:
            if val is not None and self.l(key).input_value() != str(val):
                self.point(self.l(key))
                self.l(key).fill(str(val))
                self.pause(520)

    def drag(self, start, end, steps=16, pace=28):
        self.page.mouse.move(*start, steps=max(1, int(self.pace * 9)))
        self.pause(230)
        super().drag(start, end, steps=steps, pace=pace * self.pace)
        self.pause(580)

    def shot(self, name, delay=270):
        if name:
            self.mark("frame", name)
            super().shot(name, delay=max(120, int(max(delay, 975) * self.pace)))

    def download(self, kind, prefix):
        self.mark("download", prefix + "." + kind)
        result = super().download(kind, prefix)
        self.pause(830)
        return result


def transcode(source, target):
    """Keep the browser's entire timeline, including sign-out and the restart."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-xerror",
            "-i",
            source,
            "-map",
            "0:v:0",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-preset",
            "veryfast",
            "-threads",
            "3",
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-n",
            target,
        ],
        check=True,
        timeout=900,
    )

    def check(path):
        result = subprocess.run(
            [
                ffmpeg,
                "-hide_banner",
                "-nostdin",
                "-xerror",
                "-i",
                path,
                "-map",
                "0:v:0",
                "-fps_mode",
                "passthrough",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=600,
        )
        lines = result.stderr
        frames = int(re.findall(r"frame=\s*(\d+)", lines)[-1])
        h, m, s = re.findall(r"time=(\d+):(\d+):(\d+\.\d+)", lines)[-1]
        assert "1440x900" in lines
        return dict(
            frames=frames,
            seconds=int(h) * 3600 + int(m) * 60 + float(s),
            bytes=path.stat().st_size,
            sha256=sha256(path.read_bytes()).hexdigest(),
        )

    first, second = check(source), check(target)
    assert first["frames"] == second["frames"] > 100
    assert abs(first["seconds"] - second["seconds"]) < 0.15
    return dict(browser=first, mp4=second)


def show(pw, stack, folder, cli, pace=1):
    folder = Path(folder)
    who, peer = "archstudio", "classmate"
    for name in (who, peer):
        with Student(pw, stack, folder / ("register-" + name)) as signup:
            # Wait for the signed desktop's initial Files inventory. There
            # are no Cardboard windows or projects during registration.
            with signup.page.expect_response(
                lambda r: operation(r.request) == "inventory-versions"
            ) as inventory:
                signup.sign_in(name, True)
            assert inventory.value.status == 200
            inventory.value.finished()
            signup.page.wait_for_load_state("networkidle")
            signup.sign_out()

    with Presenter(pw, stack, folder, pace) as a:
        p = a.page
        a.chapter("Sign in and open Apps → CAD → Cardboard Studio")
        a.sign_student(who)
        a.launch("01-cad")
        expect(a.l("projects").locator(".card")).to_have_count(0)
        a.shot("02-studies")
        a.chapter("Build walls, a doorway, windows and a layered skylight")
        build_pavilion(a)
        a.hit("home")
        a.ready()
        a.chapter("Shape the site with stepped contours")
        build_terrain(a)
        a.hit("home")
        a.ready()
        expect(a.l("projects").locator("img")).to_have_count(2)
        a.shot("11-projects")
        a.close()
        a.chapter("Close the studio and sign out")
        a.sign_out()
        p.wait_for_load_state("networkidle")
        a.pause(750)
        a.chapter("Restart the local backend and sign back in")
        before, after = a.restart_desktop()
        a.sign_student(who, load=False)
        a.launch()
        expect(a.l("projects").locator("img")).to_have_count(2)
        a.shot("12-reopened")
        a.open(TERRAIN)
        a.shot("13-reopened-hill")
        a.hit("home")
        a.ready()
        a.open(PAVILION)
        a.chapter("Close the skylight and save for fabrication")
        a.hit("add")
        a.tool("slab")
        a.stroke((4, 7), (9, 11))
        a.chapter("Check, approve and download the KSU sheets and print kit")
        prepare(a, "pavilion")
        assert verify_project(a, pavilion(1), approved=True)[1] == 2
        a.chapter("Match a labeled piece to the placement list and sheet map")
        expect(a.l("assembly-labels")).to_be_checked()
        a.hit("prev-sheet")
        a.l("score-piece").select_option("L2-P1")
        expect(a.l("score-help")).to_contain_text("L2-P1")
        a.shot("pavilion-piece", 2000)
        a.hit("scoring")
        a.hit("preview-plans")
        a.settled()
        expect(a.l("plan-status")).to_have_text(re.compile(r"Page 2 of .+"), timeout=15000)
        expect(a.l("plan-section").locator("option:checked")).to_have_text("Placement list")
        a.shot("pavilion-placements", 3000)
        a.l("plan-section").select_option(label="Sheet maps")
        expect(a.l("plan-status")).to_have_text(re.compile(r"Page [3-9] of .+"))
        a.shot("pavilion-map", 2400)
        a.click(a.ui.get_by_role("button", name="Close PDF preview"))
        a.chapter("Make another edit and return to the preserved approval")
        a.tab("edit")
        a.hit("add")
        a.tool("slab")
        a.stroke((5, 8), (8, 10))
        a.save()
        assert verify_project(a, pavilion(2))[1] == 3
        a.tab("make")
        expect(a.l("edition-name")).to_have_text("Draft · r3")
        a.shot("14-draft")
        a.hit("history")
        a.shot("15-history")
        a.click(a.l("edits").get_by_text("Approved r2 · " + PAVILION, exact=True))
        expect(a.l("edition-name")).to_have_text("Approved · r2")
        a.download("zip", "preserved")
        a.hit("home")
        a.ready()
        a.chapter("Preview the terrain on alternate stock")
        a.open(TERRAIN)
        prepare(a, "terrain", "36x48")
        assert verify_project(a, terrain(), approved=True)[1] == 1
        a.hit("home")
        a.ready()
        a.shot("16-complete")
        a.close()
        a.sign_out()
        a.chapter("Check the private shelf from another account")
        a.sign_student(peer, load=False)
        a.launch()
        expect(a.l("projects").locator(".card")).to_have_count(0)
        a.shot("17-private")
        a.pause(2200)
        a.chapter("Explore the library and try a private copy")
        a.library()
        a.shot("18-library", 2500)
        a.click(a.ui.locator('#architecture [data-study="cottage-site"] .peek'))
        expect(a.l("study-name")).to_have_text("Hilltop Cottage")
        expect(a.l("save-button")).to_be_hidden()
        a.rendered()
        a.shot("19-hilltop", 2400)
        a.hit("edit-study")
        a.unsaved()
        expect(a.l("project-title")).to_have_text("Hilltop Cottage")
        a.shot("20-copy", 2100)
        a.hit("home")
        a.choose("Discard", "21-decide")
        a.ready()
        expect(a.l("projects").locator(".card")).to_have_count(0)
        a.shot("22-empty", 2400)
        assert len(a.context.pages) == 1 and not p.is_closed()
        video = p.video
        assert sum(op == "project-save" for op, code in a.metrics["operations"]) == 4
    source = video.path()
    target = folder / "cardboard-studio.mp4"
    geometry = {
        "pavilion": verify_kit(folder / "pavilion.zip", pavilion(1), 2, "approved", cli, direct=True),
        "terrain": verify_kit(
            folder / "terrain.zip", terrain(), 1, "approved", cli, bed="36x48", direct=True
        ),
    }
    assert (folder / "preserved.zip").read_bytes() == (folder / "pavilion.zip").read_bytes()
    write_result(folder / "geometry.json", geometry)
    print("Transcoding continuous video", flush=True)
    summary = transcode(source, target)
    assert a.chapters[-1]["seconds"] < summary["mp4"]["seconds"]
    summary.update(chapters=a.chapters, events=a.events, backend=[before, after], pace=pace, webm=source.name)
    write_result(folder / "recording.json", summary)
    return summary
