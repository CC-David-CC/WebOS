"""A continuous student exercise. All editing, review and downloads use the UI."""

import re
from pathlib import Path

from playwright.sync_api import expect

from browser import Student, midpoint, write_result
from studies import browse
from projects import (
    PAVILION,
    TERRAIN,
    digest,
    identity,
    pavilion,
    terrain,
    verify_project,
)


def inspect_model(a, shot, *, full=False):
    compact = a.l("show-views").is_visible()
    if compact:
        a.tab("views")
    a.rendered("tiled-canvas")
    expect(a.l("tiles")).to_have_attribute("data-views", "iso front right")
    if full:
        a.l("show").select_option("through")
        a.l("show").select_option("single")
        a.l("show").select_option("all")
        a.shot(shot + "-views")
    a.tab("explore")
    a.rendered()
    a.shot(shot + "-orbit", 490)
    if full:
        a.hit("view-front")
        expect(a.l("viewer-camera")).to_have_attribute("data-view", "front")
        a.hit("view-iso")
        canvas = a.l("viewer-canvas")
        old = a.rendered()[2]
        a.drag(midpoint(canvas, -0.22, 0.04), midpoint(canvas, 0.01, -0.04))
        a.page.wait_for_timeout(200)
        assert a.rendered()[2] > old
        a.hit("reset")
        a.hit("layers-exploded")
        expect(a.l("layers-exploded")).to_have_attribute("aria-pressed", "true")
        a.shot(shot + "-exploded")
        a.hit("layers-all")
        a.hit("mode-fly")
        expect(a.l("mode-fly")).to_have_attribute("aria-pressed", "true")
        old = a.rendered()[2]
        if a.touch:
            a.drag(midpoint(canvas), midpoint(canvas, 0.02, 0.03))
        else:
            a.page.keyboard.down("w")
            a.page.wait_for_timeout(280)
            a.page.keyboard.up("w")
        a.page.wait_for_timeout(200)
        assert a.rendered()[2] > old
        a.hit("mode-orbit")
        a.hit("reset")
    a.hit("exit")
    expect(a.l("studio")).to_have_attribute("data-page", "edit")


def build_pavilion(a):
    a.new(PAVILION, shot="03-settings")
    a.shot("04-blank")
    a.tool("outline", 18)
    a.stroke((2, 4), (12, 15))
    expect(a.l("tile-total")).to_have_text("756")
    a.tool("wall", 18)
    a.stroke((7, 4), (7, 9))
    a.tool("door", 13)
    a.stroke((5, 15), (6, 15))
    expect(a.cell(5, 15)).to_have_attribute("aria-pressed", "false")
    a.tool("window", 6, 6)
    a.stroke((12, 7), (12, 11))
    a.stroke((8, 15), (10, 15))
    a.shot("05-openings")
    a.hit("undo")
    expect(a.l("tile-total")).to_have_text("790")
    a.hit("redo")
    expect(a.l("tile-total")).to_have_text("772")
    a.hit("add")
    expect(a.l("level")).to_have_value("18")
    a.tool("slab")
    a.stroke((1, 3), (13, 16))
    a.tool("erase")
    for y in (8, 9, 10):
        a.stroke((5, y), (8, y))
    a.hit("repeat")
    a.shot("06-repeat")
    a.hit("duplicate")
    expect(a.l("level")).to_have_value("19")
    a.hit("add")
    a.tool("outline", 2)
    a.stroke((4, 7), (9, 11))
    expect(a.l("tile-total")).to_have_text("1148")
    a.shot("07-skylight")
    inspect_model(a, "08-pavilion", full=True)
    a.unsaved()
    assert not a.request("project-list", {"after": None})["projects"]
    a.save()
    a.shot("08-saved")


def build_terrain(a):
    a.new(TERRAIN, thickness="4.5")
    a.tool("terrain", 6)
    a.stroke((1, 2), (14, 17))
    a.hit("add")
    expect(a.l("level")).to_have_value("6")
    a.tool("terrain", 2)
    a.stroke((6, 7), (9, 12))
    a.shot("09-terraces")
    inspect_model(a, "10-hill")
    a.unsaved()
    a.save()


def construct(a):
    a.launch("01-cad")
    expect(a.l("projects").locator(".card")).to_have_count(0)
    a.shot("02-studies")
    browse(a)
    build_pavilion(a)
    a.hit("home")
    a.ready()
    build_terrain(a)
    a.hit("home")
    a.ready()
    expect(a.l("projects").locator("img")).to_have_count(2)
    a.shot("11-projects")
    a.close()
    return [verify_project(a, doc) for doc in (pavilion(), terrain())]


def prepare(a, project, bed="24x36"):
    if project == "pavilion":
        a.prepare("13-save-for-preview")
    else:
        a.tab("make")
    expect(a.l("bed")).to_have_value("24x36")
    if bed != "24x36":
        a.l("bed").select_option(bed)
        a.settled()
    expect(a.l("sheet-info")).to_have_text(re.compile(r"1 of [1-9]\d*"))
    expect(a.l("quantity")).to_contain_text("0 scores")
    a.shot(project + "-preview")
    a.hit("approve")
    expect(a.l("approved")).to_have_attribute("aria-pressed", "true", timeout=15000)
    a.settled()
    a.shot(project + "-approved")
    count = int(a.l("sheet-info").inner_text().split()[-1])
    for i in range(1, count + 1):
        if i > 1:
            a.hit("next-sheet")
        expect(a.l("sheet-info")).to_have_text(f"{i} of {count}")
        a.download("ai", project + f"-{i:02}")
    a.download("pdf", project)
    a.download("zip", project)


def approve_check(a, document):
    row, n = verify_project(a, document, approved=True)
    expected = {
        "ordinal": n,
        "approved": n,
        "approvedRevision": row["acceptedRevision"],
        "approvedDigest": digest(document),
    }
    assert a.request("project-approve", identity(row)) == expected
    assert a.request("project-review", identity(row)) == expected
    return row, n


def finish(a, saved):
    a.launch()
    expect(a.l("projects").locator("img")).to_have_count(2)
    a.shot("12-reopened")
    a.open(TERRAIN)
    assert verify_project(a, terrain()) == saved[1]
    expect(a.l("level")).to_have_value("7")
    a.shot("13-reopened-hill")
    a.hit("home")
    a.ready()
    a.open(PAVILION)
    assert verify_project(a, pavilion()) == saved[0]
    expect(a.l("level")).to_have_value("21")
    a.hit("add")
    a.tool("slab")
    a.stroke((4, 7), (9, 11))
    prepare(a, "pavilion")
    building, n = approve_check(a, pavilion(1))
    assert n == saved[0][1] + 1
    a.tab("edit")
    a.hit("add")
    a.tool("slab")
    a.stroke((5, 8), (8, 10))
    a.save()
    a.tab("make")
    draft, m = verify_project(a, pavilion(2))
    assert m == n + 1
    expect(a.l("edition-name")).to_have_text(f"Draft · r{m}")
    a.shot("14-draft")
    a.download("zip", "draft")
    a.hit("approved")
    expect(a.l("edition-name")).to_have_text(f"Approved · r{n}")
    a.download("zip", "preserved")
    assert verify_project(a, pavilion(1), row=building, approved=True) == (building, n)
    a.hit("history")
    a.l("revisions").wait_for()
    a.shot("15-history")
    a.click(a.l("edits").get_by_text(f"Saved r{saved[0][1]} · {PAVILION}", exact=True))
    expect(a.l("edition-name")).to_have_text(f"Saved · r{saved[0][1]}")
    a.download("zip", "history")
    a.hit("home")
    a.ready()
    a.open(TERRAIN)
    prepare(a, "terrain", "36x48")
    hill, t = approve_check(a, terrain())
    a.hit("home")
    a.ready()
    expect(a.l("projects").locator("img")).to_have_count(2)
    a.shot("16-complete")
    a.close()
    return {
        "pavilion": (building, n),
        "terrain": (hill, t),
        "draft": (draft, m),
        "preserved": (building, n),
        "history": saved[0],
    }


def denied(a, versions):
    a.launch()
    expect(a.l("projects").locator(".card")).to_have_count(0)
    a.shot("17-private")
    assert not a.request("project-list", dict(after=None))["projects"]
    with a.faults("project-open", "project-preview", "project-export"):
        for key in ("pavilion", "draft", "terrain"):
            item = identity(versions[key][0])
            a.request("project-open", item, status=404)
            check = dict(**item, version="draft" if key == "draft" else "approved")
            a.request("project-preview", check, True, 404)
            a.request("project-export", dict(check, format="pdf"), True, 404)
            for kind in ("zip", "ai"):
                fields = dict(check, format=kind, bed="24x36", scores=[])
                if kind == "ai":
                    fields["sheet"] = 1
                a.request("project-export", fields, True, 404)
    a.close()


def exercise(pw, stack, folder, size):
    folder = Path(folder)
    owner = "student" + size
    print("Construct", size, flush=True)
    with Student(pw, stack, folder / "create", size) as a:
        a.sign_in(owner, True)
        saved = construct(a)
    pid = stack.process.pid
    restart = stack.restart()
    assert pid != restart
    print("Reopen and fabricate", size, flush=True)
    with Student(pw, stack, folder / "reopen", size) as a:
        a.sign_in(owner)
        versions = finish(a, saved)
    write_result(folder / "journey.json", dict(pid=pid, restarted=restart, owner=owner, versions=versions))
    print("Second student", size, flush=True)
    with Student(pw, stack, folder / "other", size) as b:
        b.sign_in("other" + size, True)
        denied(b, versions)
    print("Passed UI", size, flush=True)
    return versions
