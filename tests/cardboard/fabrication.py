"""Real editor score picking and signed owner-only corner, poster and gap cases."""

from pathlib import Path

from playwright.sync_api import expect

from browser import Student, write_result
from database import counts, subject
from projects import identity, model, rectangle, save_fields, verify_project
from verify_exports import verify_kit


def fixtures():
    small = rectangle(2, 3, 5, 6)
    # The island touches the ring at one vertex only. The inner two cells
    # are separate holes touching only at a vertex. Preserve both air gaps.
    ring = rectangle(0, 0, 5, 5) - {(1, 1), (2, 2)}
    pattern = ring | {(6, 6), (7, 7)}
    plate = rectangle(0, 0, 11, 11) - rectangle(3, 3, 8, 8)
    return {
        "scores": model("Fold study", {0: small}),
        "corners": model("Courtyard islands", {0: pattern, 3: pattern, 8: {(4, 5), (4, 6)}}),
        "poster": model("Full bed study", {z: plate for z in (0, 1, 2, 4, 5)}, width=12, depth=12, side=25400),
        "gap": model(
            "Top of envelope", {0: {(0, 0)}, 304799: {(47, 47)}}, thickness=1, width=48, depth=48, side=6350
        ),
        "empty": model("Empty grid", {}),
    }


SCORES = [[0, 3, 3, "v"], [0, 5, 6, "h"]]


def mark(a):
    def edge(name, active):
        selection = a.ui.get_by_role("button", name="Score " + name, exact=True)
        a.click(selection)
        a.settled()
        expect(selection).to_have_attribute("aria-pressed", str(active).lower())

    a.hit("scoring")
    a.click(a.ui.get_by_role("button", name="Score L0-P1", exact=True))
    expect(a.ui.locator("#layout .hit")).to_have_count(24)
    edge("vertical edge 3, 3", True)
    edge("vertical edge 3, 3", False)
    expect(a.l("quantity")).to_contain_text("0 scores")
    edge("vertical edge 3, 3", True)
    edge("horizontal edge 5, 6", True)
    expect(a.l("quantity")).to_contain_text("2 scores")
    a.shot("selected-edges")
    a.hit("scoring")
    a.hit("scoring")
    expect(a.ui.locator("#layout .score")).to_have_count(2)


def invalid(a, row):
    edition = dict(identity(row), version="approved", bed="24x36", scores=[])
    changes = [
        dict(bed="24x24"),
        dict(bed=123),
        dict(scores=[[0, 2, 3, "v"]]),
        dict(scores=[[1, 3, 3, "v"]]),
        dict(scores=[[0, 3, 3, "x"]]),
        dict(scores=[SCORES[0]] * 2),
        dict(scores=[[False, 3, 3, "v"]]),
        dict(scores=[SCORES[0]] * 4097),
        dict(scores="auto"),
        dict(scores=None),
        dict(version="public"),
    ]
    with a.faults("project-layout", "project-export"):
        for change in changes:
            a.request("project-layout", dict(edition, **change), status=403)
            a.request("project-export", dict(edition, format="zip", **change), True, 403)
        for number in (0, 2, True, -1, "1"):
            a.request("project-export", dict(edition, format="ai", sheet=number), True, 403)
        a.request("project-export", dict(edition, format="ai", sheet=1, document={}), True, 403)
    return 2 * len(changes) + 6


def exercises(pw, stack, folder, cli):
    folder = Path(folder)
    results = {}
    who = "cuttinglab"
    with Student(pw, stack, folder) as a:
        a.sign_in(who, True)
        for key, doc in fixtures().items():
            print("Fabrication", key, flush=True)
            # The first case is drawn on screen. The later signed fixtures
            # exercise precise edge conditions independently of pointer input.
            if key != "scores":
                a.request("project-save", save_fields(doc))
            a.launch()
            if key == "scores":
                a.new(doc["name"])
                a.tool("slab")
                a.stroke((2, 3), (5, 6))
                a.save()
            else:
                a.open(doc["name"])
            a.tab("make")
            if key == "scores":
                mark(a)
            if key == "empty":
                expect(a.l("layout-message")).to_be_visible()
                expect(a.l("ai")).to_be_disabled()
                expect(a.l("scoring")).to_be_disabled()
            a.hit("approve")
            a.settled()
            expect(a.l("approved")).to_have_attribute("aria-pressed", "true")
            a.shot(key)
            row, n = verify_project(a, doc, approved=True)
            assert n == 1
            if key == "scores":
                expect(a.l("quantity")).to_contain_text("2 scores")
                before = counts(stack, subject(stack, who))
                a.metrics["invalidJobsDenied"] = invalid(a, row)
                assert counts(stack, subject(stack, who)) == before
            if key != "empty":
                total = int(a.l("sheet-info").inner_text().split()[-1])
                for page in range(1, total + 1):
                    if page > 1:
                        a.hit("next-sheet")
                    a.download("ai", key + f"-{page:02}")
            a.download("pdf", key)
            kit = a.download("zip", key)
            results[key] = verify_kit(
                kit, doc, n, "approved", cli, direct=True, scores=SCORES if key == "scores" else []
            )
            a.close()
    assert results["scores"]["laser"][0]["scorePaths"] == 2
    assert results["corners"]["pieces"] == 7 and results["corners"]["holeCount"] == 4
    assert len(results["poster"]["laser"]) == 3 and results["poster"]["paper"]["posterPages"] == 4
    assert results["gap"]["pieces"] == 2
    assert not results["empty"]["laser"] and not results["empty"]["pieces"]
    write_result(folder / "geometry.json", results)
    return results


def varied(pw, stack, folder, cli):
    """Verify mixed-topology and non-round physical scales beyond the demo designs."""
    from base64 import b64decode
    from hashlib import sha256
    from random import Random

    seed = 25400
    rng = Random(seed)
    results = {}
    with Student(pw, stack, folder) as a:
        a.sign_in("printscale", True)
        # Vary occupancy and the location of the 8 × 10 inch poster seams.
        # The fourth and sixth copies of the pattern share a template.
        for i, side in enumerate(
            [6350, 6351, 9700, 12700, 15343, 18221, 20000, 25400, 25401, 38100, 101600, 304800]
        ):
            key = f"scale-{side}"
            print("Checking mixed geometry", side, "µm", flush=True)
            size = min(304800 // side, 24)
            field = sorted(rectangle(0, 0, size - 1, size - 1))
            perimeter = set(field) - rectangle(1, 1, size - 2, size - 2)
            shape = {xy for xy in field if rng.random() < 0.45} | {(0, 0), (size - 1, size - 1)}
            holes = {xy for xy in field if rng.random() < 0.7} | perimeter
            layers = {0: shape, 3: holes, 5: holes}
            name = f"Plate {i + 1} · {side} µm"
            doc = model(name, layers, width=size, depth=size, side=side, thickness=1125)
            bed = "36x48" if i % 2 else "24x36"
            # Score a sample of edges between occupied neighbors only.
            seams = [
                [z, x, y, axis]
                for z, cells in layers.items()
                for x, y in sorted(cells)
                for axis, other in [("h", (x, y - 1)), ("v", (x - 1, y))]
                if other in cells
            ]
            marks = rng.sample(seams, min(len(seams), 9))
            row = a.request("project-save", save_fields(doc))
            a.request("project-approve", identity(row))
            assert verify_project(a, doc, approved=True) == (row, 1)
            fields = dict(identity(row), version="approved", bed=bed, scores=marks, format="zip")
            data = a.page.evaluate(
                """async fields=>{
                const {files}=await serverFileContext();
                const r=await files.request('project-export',{resource:'cardboard-studio',...fields},null,true);
                let result='';
                for(let i=0;i<r.data.length;i+=8192) result+=String.fromCharCode(...r.data.slice(i,i+8192));
                return {body:btoa(result),revision:r.acceptedRevision,hash:r.sha256};
            }""",
                fields,
            )
            kit = folder / (key + ".zip")
            kit.write_bytes(b64decode(data["body"], validate=True))
            assert data["revision"] == row["acceptedRevision"]
            assert data["hash"] == sha256(kit.read_bytes()).hexdigest()
            results[key] = verify_kit(kit, doc, 1, "approved", cli, bed=bed, scores=marks)
        a.metrics["seed"] = seed
        write_result(folder / "geometry.json", results)
    return results
