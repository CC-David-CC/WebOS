"""Trace part IDs through the editor, signed plan preview and both AI options."""

import re
from zipfile import ZipFile

import vectorcraft
from browser import Student, write_result
from database import counts, subject
from fabrication import SCORES, fixtures, mark
from playwright.sync_api import expect
from projects import identity, pavilion, save_fields, verify_project
from verify_exports import reopen_ai, verify_kit
from workshop import fit


def preview(a, name):
    a.hit("preview-plans")
    a.settled()
    view = a.l("plan-view")
    canvas = view.locator("canvas")
    expect(canvas).to_be_visible(timeout=15000)
    expect(a.l("plan-status")).to_have_text(re.compile(r"Page 2 of .+"))
    expect(a.l("plan-section").locator("option:checked")).to_have_text("Placement list")
    assert not fit(a, name + "-preview")["issues"]
    a.shot(name + "-list")
    checksum = a.metrics["transport"][-1][-1]
    assert checksum
    a.hit("plan-next")
    expect(a.l("plan-status")).to_have_text(re.compile(r"Page 3 of .+"))
    a.hit("plan-prev")
    expect(a.l("plan-status")).to_have_text(re.compile(r"Page 2 of .+"))
    a.l("plan-section").select_option(label="Sheet maps")
    expect(a.l("plan-status")).to_have_text(re.compile(r"Page [3-9] of .+"))
    a.shot(name + "-map")
    a.hit("plan-plus")
    expect(a.l("plan-fit")).to_have_text("150%")
    expect(a.l("plan-status")).to_have_text(re.compile(r"Page [3-9] of .+"))
    assert view.evaluate("v=>v.scrollWidth>v.clientWidth")
    a.hit("plan-fit")
    expect(a.l("plan-fit")).to_have_text("Fit")
    a.l("plan-page").fill("1")
    a.l("plan-page").press("Enter")
    expect(a.l("plan-status")).to_have_text(re.compile(r"Page 1 of .+"))
    expect(a.l("plan-prev")).to_be_disabled()
    if name == "marked":
        with a.page.expect_download() as captured:
            a.hit("save-plans")
        captured.value.save_as(a.folder / "preview.pdf")
    else:
        a.click(a.ui.get_by_role("button", name="Close PDF preview"))
    expect(canvas).to_have_count(0)
    a.settled()
    return checksum


def compare_layers(folder, sheets, cli):
    with ZipFile(folder / "marked.zip") as left, ZipFile(folder / "plain.zip") as right:
        for index in range(sheets):
            key = f"laser/sheet-{index + 1:02}.ai"
            marked = reopen_ai(left.read(key), cli)
            plain = reopen_ai(right.read(key), cli)
            assert marked["artboards"] == plain["artboards"]
            assert marked["layers"][:2] == plain["layers"]
            assert marked["layers"][2]["kind"]["children"]


def choices(pw, stack, folder, size, cli):
    doc, cell, pid, scores = (
        (fixtures()["scores"], (2, 3), "L0-P1", SCORES)
        if size == "desktop"
        else (pavilion(1), (5, 8), "L22-P1", [])
    )
    who = "labels" + size
    results = {}
    with Student(pw, stack, folder, size) as a:
        a.sign_in(who, True)
        a.request("project-save", save_fields(doc))
        a.launch()
        a.open(doc["name"])
        a.tool("select")
        a.click(a.cell(*cell))
        expect(a.l("hint")).to_contain_text(pid + " · Layer")
        a.tab("make")
        option = a.l("assembly-labels")
        expect(option).to_be_checked()
        if scores:
            mark(a)
        a.hit("assembly-labels")
        a.settled()
        a.hit("approve")
        a.settled()
        expect(option).not_to_be_checked()
        for bed in ("36x48", "24x36"):
            a.l("bed").select_option(bed)
            a.settled()
            expect(option).not_to_be_checked()
        row, n = verify_project(a, doc, approved=True)
        assert n == 1
        owner = subject(stack, who)
        initial = counts(stack, owner)
        edition = dict(identity(row), version="approved", bed="24x36", scores=scores)
        with a.faults("project-layout", "project-export"):
            for bad in (0, 1, "false", None, {}):
                fields = dict(edition, labels=bad)
                a.request("project-layout", fields, status=403)
                for fmt in ("zip", "pdf", "ai"):
                    extra = {"sheet": 1} if fmt == "ai" else {}
                    a.request("project-export", dict(fields, format=fmt, **extra), True, 403)
        sheets = int(a.l("sheet-info").inner_text().split()[-1])
        for name, enabled in (("plain", False), ("marked", True)):
            if enabled:
                a.hit("assembly-labels")
                a.settled()
            expect(option).to_be_checked(checked=enabled)
            # The phone scrolls vertically between the controls and the sheet.
            # Measure at the top so offscreen controls behind the fixed tabs
            # are not interpreted as overlapping buttons.
            a.l("history").scroll_into_view_if_needed()
            assert not fit(a, name + "-sheets")["issues"]
            shown = a.ui.locator("#layout .assembly-mark")
            assert (shown.count() > 0) == enabled
            if scores:
                a.l("score-piece").select_option(pid)
                expect(a.ui.locator("#layout .score")).to_have_count(2)
                expect(shown).to_have_count(int(enabled))
                a.shot(name + "-detail")
                a.hit("scoring")
            checksum = preview(a, name)
            for index in range(1, sheets + 1):
                if index > 1:
                    a.hit("next-sheet")
                assert (shown.count() > 0) == enabled
                a.download("ai", name + f"-{index:02}")
            for _ in range(sheets - 1):
                a.hit("prev-sheet")
            pdf = a.download("pdf", name)
            kit = a.download("zip", name)
            results[name] = result = verify_kit(
                kit, doc, n, "approved", cli, direct=True, scores=scores, labels=enabled
            )
            assert result["pdfSHA256"] == checksum
            assert result["paper"]["placementRows"] == (1 if scores else 35)
            if enabled:
                assert pdf.read_bytes() == (folder / "preview.pdf").read_bytes()
        compare_layers(folder, sheets, cli)
        a.hit("assembly-labels")
        a.settled()
        expect(option).not_to_be_checked()
        a.close()
        a.launch()
        a.open(doc["name"])
        a.tab("make")
        expect(option).to_be_checked()
        assert verify_project(a, doc, approved=True) == (row, n)
        assert counts(stack, owner) == initial
        a.close()
    write_result(folder / "geometry.json", results)


def exercise(pw, stack, folder, cli):
    for size in ("desktop", "phone"):
        print("Checking assembly labels", size, flush=True)
        choices(pw, stack, folder / size, size, cli)
    files = sorted((folder / "desktop").glob("*.ai"))
    assert len(files) == 2
    vectorcraft.compare(pw, stack, folder / "vectorcraft", files, cli, unmarked={"plain-01.ai"})
