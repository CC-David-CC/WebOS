"""Starter library, signed copies, immutable originals and one project per design."""

from copy import deepcopy
from pathlib import Path

from playwright.sync_api import expect

from browser import Student, write_result
from projects import digest, identity, verify_project
from verify_exports import verify_kit
from workshop import pixels
import vectorcraft


PAIRS = [
    ("Vernacular", "cottage", "Gable Cottage", "Hilltop Cottage", 17, 5, 1188, 3008),
    ("Classical", "hall", "Column Hall", "Hillside Hall", 16, 5, 1836, 3806),
    ("Mediterranean", "court", "Garden Court", "Coastal Court", 14, 4, 1247, 3265),
    ("Modernist", "pavilion", "Ribbon Pavilion", "Bluff Pavilion", 11, 6, 1060, 3957),
    ("Brutalist", "gallery", "Stepped Gallery", "Ravine Gallery", 18, 5, 1306, 3610),
]


def inventory(a):
    response = a.request("studies")
    assert set(response) == {"architecture", "studies"}
    assert {s["id"] for s in response["studies"]} == {"gable-house", "future-shock", "wandering-arch"}
    entries = response["architecture"]
    assert len(entries) == len({s["id"] for s in entries}) == len({s["preview"] for s in entries}) == 10
    for i, (style, stem, name, alternate, height, levels, plain_count, total) in enumerate(PAIRS):
        plain, site = entries[2 * i : 2 * i + 2]
        assert plain["style"] == site["style"] == style
        assert (plain["id"], site["id"]) == (stem + "-building", stem + "-site")
        assert (plain["site_layers"], site["site_layers"]) == (0, levels)
        for entry in (plain, site):
            assert set(entry) == {"id", "style", "document", "site_layers", "description", "preview"}
            doc = entry["document"]
            assert set(doc) == {
                "name",
                "thickness_um",
                "tile_size_um",
                "width_cells",
                "depth_cells",
                "layers",
            }
            assert doc["width_cells"] == doc["depth_cells"] == 24
            assert (doc["tile_size_um"], doc["thickness_um"]) == (6350, 4500)
            assert len(doc["layers"]) == height + entry["site_layers"]
        building = plain["document"]
        combined = site["document"]
        assert (building["name"], combined["name"]) == (name, alternate)
        assert sum(map(len, building["layers"].values())) == plain_count
        assert sum(map(len, combined["layers"].values())) == total
        for z in range(height):
            assert building["layers"][str(z)] == combined["layers"][str(z + levels)]
        for z in range(1, levels):
            assert set(map(tuple, combined["layers"][str(z)])) < set(
                map(tuple, combined["layers"][str(z - 1)])
            )
    return entries


def card(a, key):
    return a.ui.locator(f'#architecture [data-study="{key}"]')


def fit(a):
    issues = a.l("shelf").evaluate("""s=>{
      const visible = e=>e.getClientRects().length && e.clientWidth>0;
      const nodes=[s,...s.querySelectorAll('.scroll, .library,.study-pair,.model-card,.model-info,button,h3,h2,h1,select,label')].filter(visible);
      return nodes.filter(n=>n.scrollWidth>n.clientWidth+2||n.getBoundingClientRect().right>innerWidth+2)
          .map(n=>[n.id,n.className,n.innerText.slice(0,40),n.scrollWidth,n.clientWidth]);
    }""")
    assert not issues, issues


def browse(a):
    """Run from an empty account in each tested window size."""
    assert not any(op == "studies" for op, code in a.metrics["operations"])
    fit(a)
    a.library()
    fit(a)
    expect(a.ui.locator("#architecture .model-card:visible")).to_have_count(10)
    a.shot("02-library")
    a.l("style-filter").select_option("Modernist")
    expect(a.ui.locator("#architecture .model-card:visible")).to_have_count(2)
    a.click(card(a, "pavilion-site").locator(".peek"))
    expect(a.l("study-name")).to_have_text("Bluff Pavilion")
    expect(a.l("save-button")).to_be_hidden()
    pixels(a, "bluff")
    a.shot("02-inspect")
    a.hit("leave-study")
    expect(a.l("style-filter")).to_have_value("Modernist")
    a.click(card(a, "pavilion-building").locator(".use"))
    a.unsaved()
    expect(a.l("project-title")).to_have_text("Ribbon Pavilion")
    a.hit("home")
    a.choose("Discard")
    a.ready()
    assert not a.request("project-list", {"after": None})["projects"]
    assert not any(op == "project-save" for op, code in a.metrics["operations"])


def exercises(pw, stack, folder, cli):
    """Inspect every version, then explicitly save, approve and export a private copy."""
    folder = Path(folder)
    geometry, originals = {}, {}
    with Student(pw, stack, folder / "copies") as a:
        a.sign_in("modelstudies", True)
        a.launch()
        expect(a.l("projects").locator(".card")).to_have_count(0)
        a.library()
        entries = inventory(a)
        for i, entry in enumerate(entries):
            key, doc = entry["id"], entry["document"]
            print("Inspect and copy", doc["name"], flush=True)
            if i:
                a.library()
            a.l("style-filter").select_option(entry["style"])
            fit(a)
            expect(a.ui.locator("#architecture .model-card:visible")).to_have_count(2)
            if not i % 2:
                a.shot(key.split("-")[0] + "-pair")
            a.click(card(a, key).locator(".peek"))
            expect(a.l("study-name")).to_have_text(doc["name"])
            expect(a.l("save-button")).to_be_hidden()
            pixels(a, key)
            a.shot(key + "-3d")
            a.page.keyboard.press("Control+s")
            if i % 2:
                a.hit("exit")
                expect(a.l("style-filter")).to_have_value(entry["style"])
                a.click(card(a, key).locator(".use"))
            else:
                a.hit("edit-study")
            a.unsaved()
            expect(a.l("project-title")).to_have_text(doc["name"])
            expect(a.l("tile-total")).to_have_text(str(sum(map(len, doc["layers"].values()))))
            assert sum(op == "project-save" for op, code in a.metrics["operations"]) == i
            a.save()
            row, ordinal = verify_project(a, doc)
            assert ordinal == 1 and not a.request("project-review", identity(row))["approvedRevision"]
            originals[key] = row
            a.tab("make")
            a.settled()
            expect(a.l("sheet-info")).to_have_text("1 of 1")
            a.hit("approve")
            expect(a.l("approved")).to_have_attribute("aria-pressed", "true", timeout=15000)
            a.settled()
            assert verify_project(a, doc, approved=True) == (row, 1)
            a.shot(key + "-layout")
            a.download("ai", key + "-01")
            a.download("pdf", key)
            kit = a.download("zip", key)
            geometry[key] = verify_kit(kit, doc, 1, "approved", cli, direct=True)
            a.hit("home")
            a.ready()
            expect(a.l("projects").locator("img")).to_have_count(i + 1)
        assert len(set(x["id"] for x in originals.values())) == 10
        write_result(folder / "geometry.json", geometry)
        a.shot("ten-saved")
        # Changing the title and saving edits advances the same item.
        first = entries[0]
        original = originals[first["id"]]
        changed = deepcopy(first["document"])
        a.open(changed["name"])
        a.hit("configure")
        changed["name"] = "My taller cottage"
        a.l("name").fill(changed["name"])
        a.hit("create")
        a.unsaved()
        a.save()
        renamed, n = verify_project(a, changed)
        assert renamed["id"] == original["id"] and n == 2
        a.hit("add")
        a.click(a.cell(11, 9))
        changed["layers"]["17"] = [[11, 9]]
        a.save()
        edited, n = verify_project(a, changed)
        assert edited["id"] == original["id"] and n == 3
        a.tab("make")
        a.hit("history")
        expect(a.l("edits").locator("button")).to_have_count(3)
        a.shot("same-project")
        a.click(a.l("edits").get_by_text("Approved r1 · Gable Cottage", exact=True))
        expect(a.l("edition-name")).to_have_text("Approved · r1")
        preserved = a.download("zip", "preserved")
        assert preserved.read_bytes() == (a.folder / "cottage-building.zip").read_bytes()
        a.hit("home")
        a.ready()
        expect(a.l("projects").locator("img")).to_have_count(10)
        expect(a.l("projects").get_by_text(changed["name"], exact=True)).to_have_count(1)
        expect(a.l("projects").get_by_text("Gable Cottage", exact=True)).to_have_count(0)
        a.library()
        a.click(card(a, first["id"]).locator(".use"))
        a.unsaved()
        expect(a.l("project-title")).to_have_text("Gable Cottage")
        expect(a.l("tile-total")).to_have_text("1188")
        a.save()
        a.hit("home")
        a.ready()
        expect(a.l("projects").locator("img")).to_have_count(11)
        new, n = verify_project(a, first["document"])
        assert new["id"] != original["id"] and n == 1
        assert not a.request("project-review", identity(new))["approvedRevision"]
        a.library()
        a.click(card(a, first["id"]).locator(".peek"))
        expect(a.l("study-name")).to_have_text("Gable Cottage")
        a.hit("edit-study")
        a.unsaved()
        numbered = dict(first["document"], name="Gable Cottage 2")
        expect(a.l("project-title")).to_have_text(numbered["name"])
        a.shot("numbered-copy")
        a.save()
        a.hit("home")
        a.ready()
        expect(a.l("projects").locator("img")).to_have_count(12)
        second, n = verify_project(a, numbered)
        assert second["id"] not in (new["id"], original["id"]) and n == 1
        assert not a.request("project-review", identity(second))["approvedRevision"]
        assert verify_project(a, first["document"]) == (new, 1)
        assert verify_project(a, changed) == (edited, 3)
        a.library()
        a.click(card(a, first["id"]).locator(".use"))
        a.unsaved()
        expect(a.l("project-title")).to_have_text("Gable Cottage 3")
        a.hit("home")
        a.choose("Discard")
        a.ready()
        expect(a.l("projects").locator("img")).to_have_count(12)
        assert inventory(a) == entries
        a.close()
        a.sign_out()
        before, after = a.restart_desktop()
        a.sign_in("libraryvisitor", True, load=False)
        a.launch()
        expect(a.l("projects").locator(".card")).to_have_count(0)
        assert not a.request("project-list", {"after": None})["projects"]
        a.library()
        assert inventory(a) == entries
        assert changed["name"] not in a.ui.locator("body").inner_text()
        a.shot("library-for-new-account")
        a.hit("back-library")
        a.ready()
        with a.faults("project-open", "project-export"):
            for row in [*originals.values(), new, second]:
                a.request("project-open", identity(row), status=404)
                params = dict(identity(row), version="approved", format="zip", bed="24x36", scores=[])
                a.request("project-export", params, True, 404)
        a.close()
    write_result(
        folder / "copies.json",
        dict(
            names=[e["document"]["name"] for e in entries],
            templates={x["id"]: digest(x["document"]) for x in entries},
            uniqueItems=10,
            projectsAfterRename=10,
            projectsAfterCopy=11,
            rename=[original, renamed, edited],
            newCopy=new,
            numberedCopy=second,
            projectsAfterNumberedCopy=12,
            nextNameDiscarded="Gable Cottage 3",
            backendRestart=[before, after],
            peerProjects=0,
        ),
    )
    sheets = list((folder / "copies").glob("*.ai"))
    assert len(sheets) == 10
    vectorcraft.compare(pw, stack, folder / "vectorcraft", sheets, cli)
