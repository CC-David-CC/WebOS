"""Independent metrology for downloads. No imports from the editor or its server.

Construct material boundaries directly from raw cell occupancy. Compare complete
axis intervals with multiplicity, so splitting a line is fine but doubling one
or introducing an internal seam fails. One coordinate unit is a micrometre.
"""

import json
import math
import os
import re
import subprocess
import tempfile
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import pymupdf as fitz
from projects import digest, pavilion, terrain

INCH = 25400
PT = 72 / INCH
MARGIN = 3175
CUT = (1.0, 0.0, 0.0)
SCORE = (1.0, 1.0, 0.0)
LABEL = (0.0, 0.0, 0.0)
BEDS = {"24x36": (36, 24), "36x48": (48, 36)}


def bbox(points):
    x, y = zip(*points, strict=True)
    return min(x), min(y), max(x) + 1, max(y) + 1


def connected(points):
    """Union the left and upper neighbours. A diagonal pair never shares a root."""
    root = {}

    def find(p):
        while p != root[p]:
            root[p] = root[root[p]]
            p = root[p]
        return p

    for x, y in sorted(points, key=lambda p: p[::-1]):
        p = (x, y)
        root[p] = p
        for other in ((x - 1, y), (x, y - 1)):
            if other in root:
                root[find(other)] = find(p)
    groups = defaultdict(set)
    for p in root:
        groups[find(p)].add(p)
    return list(groups.values())


def bounds(material):
    boundary = set()
    for x, y in material:
        boundary ^= {
            ((x, y), (x + 1, y)),
            ((x + 1, y), (x + 1, y + 1)),
            ((x, y + 1), (x + 1, y + 1)),
            ((x, y), (x, y + 1)),
        }
    return boundary


def segments(line, closed=True):
    points = list(map(tuple, line))
    assert len(points) >= (4 if closed else 2), points
    starts = points if closed else points[:-1]
    return list(zip(starts, points[1:] + points[: int(closed)], strict=True))


def intervals(edges):
    events = Counter()
    for edge in edges:
        (x, y), (u, v) = sorted(edge)
        assert (x == u) != (y == v), edge
        axis, offset, lo, hi = ("x", y, x, u) if y == v else ("y", x, y, v)
        events[axis, offset, lo] += 1
        events[axis, offset, hi] -= 1
    return {key: n for key, n in events.items() if n}


def same(actual, expected):
    a, b = intervals(actual), intervals(expected)
    assert a == b, (len(a), len(b), sorted(set(a.items()) ^ set(b.items()))[:10])


def inspect_manifest(m, doc, n):
    side = doc["tile_size_um"]
    assert (m["source_revision"], m["source_sha256"]) == (n, digest(doc))
    layers = {int(z): set(map(tuple, pts)) for z, pts in doc["layers"].items()}
    assert m["by_layer"] == {str(z): len(ps) for z, ps in layers.items()}
    assert m["total_tiles"] == sum(map(len, layers.values()))
    assert m["thickness_um"] == doc["thickness_um"] and m["tile_size_um"] == side
    assert m["footprint_width_um"] == side * doc["width_cells"]
    assert m["footprint_depth_um"] == side * doc["depth_cells"]
    assert m["bounding_height_um"] == (max(layers, default=-1) + 1) * doc["thickness_um"]
    assert m["fabrication"] == "connected-layer-pieces-v1"
    assert m["cut_template_format"] == "identical-layer-patterns-v1"
    parts, per_layer, patterns = {}, {}, {}
    for z, pts in sorted(layers.items()):
        groups = connected(pts)
        per_layer[str(z)] = len(groups)
        patterns.setdefault(frozenset(pts), []).append(z)
        for i, group in enumerate(groups, 1):
            parts[f"L{z}-P{i}"] = (z, group)
    assert m["by_layer_pieces"] == per_layer
    assert m["total_pieces"] == len(m["pieces"]) == len(parts)
    assert [p["id"] for p in m["pieces"]] == list(parts)
    for p in m["pieces"]:
        z, part = parts[p["id"]]
        assert p["layer"] == z and p["cell_count"] == len(part)
        assert tuple(p["bounds_cells"]) == bbox(part)
        rings = p["contours"]
        same([edge for ring in rings for edge in segments(ring)], bounds(part))
        areas = [sum(x * v - y * u for (x, y), (u, v) in segments(r)) for r in rings]
        assert sum(areas) == 2 * len(part) and sum(a > 0 for a in areas) == 1
        assert all(areas) and p["hole_count"] == len(areas) - 1
    assert m["total_cut_templates"] == len(patterns) == len(m["cut_templates"])
    for i, ((pattern, zs), t) in enumerate(zip(patterns.items(), m["cut_templates"], strict=True), 1):
        assert t == dict(
            id=f"T{i:02}",
            layers=zs,
            copies=len(zs),
            representative_layer=zs[0],
            cell_count_per_copy=len(pattern),
            pieces_per_copy=per_layer[str(zs[0])],
            bounds_cells=list(bbox(pattern)),
            physical_piece_ids=[k for k, (z, _) in parts.items() if z in zs],
        )
    return parts


def pdf_edges(shape):
    result = []
    for kind, data, *more in shape["items"]:
        if kind == "l":
            result.append((tuple(data), tuple(more[0])))
        elif kind == "re":
            result.extend(segments([data.tl, data.tr, data.br, data.bl]))
        elif kind == "qu":
            result.extend(segments([data.ul, data.ur, data.lr, data.ll]))
        else:
            raise AssertionError(f"Unexpected PDF operator {kind}")
    return result


def measured(edge):
    points = []
    for p in edge:
        um = tuple(round(n / PT) for n in p)
        for x, n in zip(um, p, strict=True):
            assert abs(x * PT - n) < 0.001, (x, n)
        points.append(um)
    return tuple(points)


def paper(pdf, doc, n, m):
    book = fitz.open(stream=pdf, filetype="pdf")
    side = doc["tile_size_um"]
    assert all(tuple(p.rect) == (0, 0, 612, 792) and not p.rotation for p in book)
    texts = [p.get_text() for p in book]
    assert "PRINT CHECK" in texts[0] and f"Revision {n} |" in texts[0]
    assert "100% / Actual Size" in texts[0] and "1-inch calibration" in texts[0]
    assert any(
        d["rect"].width == 72 and d["rect"].height == 72 and d["type"] == "s" for d in book[0].get_drawings()
    )
    jobs, posters = [], 0
    for t in m["cut_templates"]:
        a, b, c, d = t["bounds_cells"]
        cols, rows = math.ceil((c - a) * side / (8 * INCH)), math.ceil((d - b) * side / (10 * INCH))
        for r in range(rows):
            for col in range(cols):
                jobs.append((t, col, r, cols, rows))
    pages = [p for p in book if "CUT SHEET" in texts[p.number] and "Template T" in texts[p.number]]
    assert len(pages) == len(jobs)
    for page, (t, col, row, cols, rows) in zip(pages, jobs, strict=True):
        text = texts[page.number]
        assert f"CUT SHEET | Template {t['id']} | r{n} | ACTUAL SIZE" in text
        copies = t["copies"]
        assert f"Print {copies} cop" in text and f"| {t['pieces_per_copy']} piece" in text
        assert "100%, no fit-to-page" in text
        if cols * rows > 1:
            posters += 1
            assert f"POSTER: column {col + 1}/{cols}, row {row + 1}/{rows}" in text
            assert f"Print each section {copies} times" in text
        material = doc["layers"][str(t["representative_layer"])]
        x0, y0, _, _ = bbox(material)
        expected, actual = [], []
        for (x, y), (u, v) in bounds(material):
            l, r = (x - x0) * side - col * 8 * INCH, (u - x0) * side - col * 8 * INCH
            top, base = (y - y0) * side - row * 10 * INCH, (v - y0) * side - row * 10 * INCH
            if l == r and 0 <= l <= 8 * INCH and base > 0 and top < 10 * INCH:
                expected.append(((l, max(0, top)), (l, min(base, 10 * INCH))))
            if top == base and 0 <= top <= 10 * INCH and r > 0 and l < 8 * INCH:
                expected.append(((max(0, l), top), (min(r, 8 * INCH), top)))
        for shape in page.get_drawings():
            assert shape["fill"] is None and shape["type"] == "s"
            if tuple(round(c, 2) for c in shape["color"]) != (0.12, 0.28, 0.23):
                assert cols * rows > 1 and shape["dashes"].startswith("[")
                continue
            assert abs(shape["width"] - 0.7) < 1e-6
            actual.extend(measured([(x - 18, y - 36) for x, y in edge]) for edge in pdf_edges(shape))
        same(actual, expected)
    if not jobs:
        assert "0 cut pieces | ACTUAL SIZE" in "".join(texts)
    assembly = "\n".join(t for t in texts if "ASSEMBLY" in t)
    assert "ASSEMBLY OVERVIEW" in assembly and "NOT TO SCALE" in assembly
    assert "Air gaps preserve their full physical height" in assembly
    for t in m["cut_templates"]:
        assert f"Template {t['id']} | " in assembly
        assert f"repeat quantity {t['copies']} | NOT TO SCALE" in assembly
    for z in doc["layers"]:
        assert f"Layer {z}: {m['by_layer_pieces'][z]} cut piece" in assembly
        assert f"bottom {int(z) * doc['thickness_um'] / 1000:g} mm" in assembly
    return dict(pages=len(book), trueScalePages=len(jobs), posterPages=posters, calibrationPt=72)


def placements(pdf, manifest, job, parts):
    """Check every physical occurrence, including translated and scored copies."""
    book = fitz.open(stream=pdf, filetype="pdf")
    titles = [s[1] for s in book.get_toc()]
    assert titles == [
        "Print check",
        *(["Placement list", "Sheet maps"] if parts else []),
        "Cut templates",
        "Assembly order",
    ]
    templates = {pid: t["id"] for t in manifest["cut_templates"] for pid in t["physical_piece_ids"]}
    where, kinds = {}, {}
    for sheet in job["sheets"]:
        for p in sheet["placements"]:
            pid = p["id"]
            z, cells = parts[pid]
            x, y, _, _ = bbox(cells)
            where[pid] = (str(z), f"{x}, {y}", templates[pid], str(sheet["number"]))
            shape = frozenset((a - x, b - y) for a, b in cells)
            marks = frozenset(
                tuple((u - p["x_um"], v - p["y_um"]) for u, v in stroke) for stroke in p["scores"]
            )
            kinds.setdefault((shape, marks), []).append(pid)
    seen, maps, groups = {}, [], defaultdict(list)
    counts = {}
    for page in book:
        text = page.get_text()
        if "ASSEMBLY  /  WHERE EACH PIECE GOES" in text:
            rows = text.splitlines()
            for i, row in enumerate(rows):
                if row.startswith("Shape ") and row.split()[1].isdigit():
                    group = int(row.split()[1])
                    count = int(rows[i + 1].split()[0])
                    assert counts.setdefault(group, count) == count
                elif re.fullmatch(r"L[0-9]+-P[0-9]+", row):
                    assert row not in seen, row
                    seen[row] = tuple(rows[i + 1 : i + 5])
                    groups[group].append(row)
        if "ASSEMBLY  /  SHEET MAP" in text:
            assert ("AI includes black marks." if job["assembly_labels"] else "in this PDF only.") in text
            sheet = job["sheets"][len(maps)]
            maps.append(sheet["number"])
            for color, key in ((CUT, "cuts"), (SCORE, "scores"), (LABEL, "label")):
                lines = sum(bool(p[key]) for p in sheet["placements"])
                paths = [d for d in page.get_drawings() if d["color"] == color]
                assert len(paths) == lines, (key, len(paths), lines)
    assert seen == where, (len(seen), len(where))
    assert maps == list(range(1, 1 + len(job["sheets"])))
    assert {frozenset(ids) for ids in groups.values()} == {frozenset(ids) for ids in kinds.values()}
    assert all(counts[n] == len(group) for n, group in groups.items())
    return len(seen)


def reopen_ai(content, cli):
    """Open in the pinned VectorCraft CLI with no preferences or external links."""
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "sheet.ai"
        file.write_bytes(content)
        command = [Path(cli).resolve(), "--safe-mode", "run", "--in", file, "--cmd", "document.json"]
        result = subprocess.run(
            command,
            capture_output=True,
            check=True,
            cwd=tmp,
            timeout=60,
            env=dict(os.environ, VECTORCRAFT_NO_PREFS="1", HOME=tmp),
        )
        opened, read = map(json.loads, result.stdout.splitlines())
    assert opened["step"] == "open" and opened["result"]["format"] == "ai"
    assert not opened["result"]["warnings"] and not opened["result"]["missingLinks"]
    assert read["command"] == "document.json"
    return read["result"]


def check_sheet(content, sheet, expected, cli):
    """Check *both* the PDF print body and private editable Illustrator path data."""
    assert content.startswith(b"%PDF-") and b"/Illustrator" in content
    width, height = (sheet[k + "_um"] * PT for k in ("width", "height"))
    pdf = fitz.open(stream=content, filetype="pdf")
    assert len(pdf) == 1 and tuple(pdf[0].rect) == (0, 0, width, height)
    assert not pdf[0].get_images() and not pdf[0].get_text().strip()
    body = defaultdict(list)
    colors = (CUT, SCORE, LABEL) if LABEL in expected else (CUT, SCORE)
    names = ["Laser Cut", "Laser Score"] + (["Assembly Labels"] if LABEL in expected else [])
    widths = {CUT: PT, SCORE: PT, LABEL: 150 * PT}
    for path in pdf[0].get_drawings():
        color = path["color"]
        assert path["type"] == "s" and path["fill"] is None and path["stroke_opacity"] == 1
        assert color in colors and abs(path["width"] - widths[color]) < 1e-8 and path["dashes"] == "[] 0"
        body[color].extend(map(measured, pdf_edges(path)))
    for color in (CUT, SCORE):
        same(body[color], [e for chain in expected[color].values() for e in chain])

    if LABEL in expected:
        # Labels also contain diagonal strokes. Check each segment directly.
        assert Counter(body[LABEL]) == Counter(e for glyph in expected[LABEL].values() for e in glyph)
    obj = reopen_ai(content, cli)
    assert obj["color_mode"] == "Rgb"
    (board,) = obj["artboards"]
    assert board["rect"] == dict(x0=0, y0=0, x1=width, y1=height)
    assert [layer["name"] for layer in obj["layers"]] == names
    for layer, color in zip(obj["layers"], colors, strict=True):
        nodes = layer["kind"]["children"]
        assert len(nodes) == len(expected[color])
        assert set(item["name"] for item in nodes) == set(expected[color])
        for item in nodes:
            (style,) = item["appearance"]["items"]
            assert style["kind"] == "stroke" and abs(style["width"] - widths[color]) < 1e-12
            assert style["paint"]["type"] == "solid"
            assert style["paint"]["color"] == dict(model="rgb", r=color[0], g=color[1], b=color[2])
            assert item["kind"]["type"] == "path"
            (path,) = item["kind"]["path"]["subpaths"]
            assert path["closed"] == (color == CUT)
            assert all(set(p) == {"p"} for p in path["anchors"])
            edges = segments([p["p"] for p in path["anchors"]], path["closed"])
            actual = list(map(measured, edges))
            if color == LABEL:
                assert actual == expected[color][item["name"]]
            else:
                same(actual, expected[color][item["name"]])
    return dict(
        sheet=sheet["number"],
        sha256=sha256(content).hexdigest(),
        bytes=len(content),
        widthPt=width,
        heightPt=height,
        cutPaths=len(expected[CUT]),
        scorePaths=len(expected[SCORE]),
        labelPaths=len(expected.get(LABEL, {})),
        printBody="verified",
        editableLayers="verified",
        reader="vectorcraft-cli",
    )


def laser(z, job, parts, doc, n, bed, requested, cli, direct=None, labels=True):
    assert job["assembly_labels"] is labels and job["label_stroke_um"] == 150
    assert job["label_count"] == (len(parts) if labels else 0)
    assert job["profile"] == "KSU Digital Fabrication Lab" and job["bed"] == bed
    assert (job["margin_um"], job["gap_um"], job["stroke_um"]) == (MARGIN, MARGIN, 1)
    side = doc["tile_size_um"]
    assert (job["tile_size_um"], job["source_revision"], job["source_sha256"]) == (side, n, digest(doc))
    assert job["source_name"] == doc["name"]
    assert job["piece_count"] == len(parts) and job["score_count"] == len(requested)
    assert bool(job["sheets"]) == bool(parts)
    seen, details, selected = set(), [], set()
    for i, sheet in enumerate(job["sheets"], 1):
        placed, expected = [], {CUT: {}, SCORE: {}}
        if labels:
            expected[LABEL] = {}
        w, h = sheet["width_um"], sheet["height_um"]
        assert sheet["number"] == i and (w / INCH, h / INCH) == BEDS[bed]
        assert sheet["placements"]
        for p in sheet["placements"]:
            pid = p["id"]
            assert pid not in seen
            seen.add(pid)
            layer, material = parts[pid]
            x, y, u, v = bbox(material)
            assert p["layer"] == layer and p["origin_cells"] == [x, y]
            assert (p["width_um"], p["height_um"]) == ((u - x) * side, (v - y) * side)
            l, t = p["x_um"], p["y_um"]
            r, b = l + p["width_um"], t + p["height_um"]
            assert l >= MARGIN and t >= MARGIN and r <= w - MARGIN and b <= h - MARGIN
            for L, T, R, B in placed:
                assert l - R >= MARGIN or L - r >= MARGIN or t - B >= MARGIN or T - b >= MARGIN
            placed.append((l, t, r, b))

            def point(pt, x_offset=l - x * side, y_offset=t - y * side):
                return (x_offset + pt[0] * side, y_offset + pt[1] * side)

            outlines = [(point(a), point(b)) for a, b in bounds(material)]
            scores = []
            for k, a, c, orientation in requested:
                if k == layer and (a, c) in material:
                    vertical = orientation == "v"
                    assert (a - int(vertical), c - int(not vertical)) in material
                    scores.append((point((a, c)), point((a + int(not vertical), c + int(vertical)))))
                    selected.add((k, a, c, orientation))
            label = p["label"]
            assert label["text"] == pid == "-".join(label["rows"])
            assert label["paths"] and 1000 <= label["height_um"] <= 3600
            xs, ys = zip(*(pt for line in label["paths"] for pt in line))
            x1, x2, y1, y2 = min(xs) - 600, max(xs) + 600, min(ys) - 600, max(ys) + 600
            for a in range((x1 - l) // side + x, (x2 - l) // side + x + 1):
                for c in range((y1 - t) // side + y, (y2 - t) // side + y + 1):
                    assert (a, c) in material, (pid, a, c)
            for (a, b), (u, v) in scores:
                assert x2 < a or x1 > u or y2 < b or y1 > v, (pid, label)
            if labels:
                for j, line in enumerate(label["paths"], 1):
                    expected[LABEL][f"{pid} {j}"] = segments(line, False)
            for kind, color, truth in (("cuts", CUT, outlines), ("scores", SCORE, scores)):
                found = []
                for j, line in enumerate(p[kind], 1):
                    chain = segments(line, kind == "cuts")
                    expected[color][f"{pid} {j}"] = chain
                    found.extend(chain)
                same(found, truth)
        data = z.read(f"laser/sheet-{i:02}.ai")
        if direct:
            assert direct.with_name(direct.name + f"-{i:02}.ai").read_bytes() == data
        details.append(check_sheet(data, sheet, expected, cli))
    assert seen == set(parts) and selected == set(map(tuple, requested))
    return details


def verify_kit(file, doc, n, version, cli, *, bed="24x36", scores=(), direct=False, labels=True):
    file = Path(file)
    with ZipFile(file) as z:
        assert z.testzip() is None
        assert json.loads(z.read("project.json")) == doc
        m = json.loads(z.read("manifest.json"))
        parts = inspect_manifest(m, doc, n)
        job = json.loads(z.read("laser/layout.json"))
        names = {"project.json", "manifest.json", "README.txt", "plans.pdf", "laser/layout.json"}
        names.update(f"laser/sheet-{i + 1:02}.ai" for i in range(len(job["sheets"])))
        assert sorted(names) == sorted(z.namelist())
        instructions = z.read("README.txt").decode("utf8")
        for phrase in [
            doc["name"],
            f"Revision {n} ({version})",
            "100% / Actual Size",
            "1-inch calibration square",
            "NOT TO SCALE",
            "Preserve air gaps",
            bed + " inches",
            "1:1",
            "RGB red",
            "RGB yellow",
            "0.001 mm",
            "No fill",
            "1/8 inch",
            f"{len(parts)} physical pieces",
            f"{len(job['sheets'])} sheets",
        ]:
            assert phrase in instructions, phrase
        plans = z.read("plans.pdf")
        if direct:
            assert plans == file.with_suffix(".pdf").read_bytes()
        print_check = paper(plans, doc, n, m)
        checked = laser(
            z, job, parts, doc, n, bed, scores, cli, file.with_suffix("") if direct else None, labels
        )
        print_check["placementRows"] = placements(plans, m, job, parts)
        return dict(
            name=doc["name"],
            revision=n,
            version=version,
            canonicalSHA256=digest(doc),
            cells=m["total_tiles"],
            pieces=len(parts),
            templates=m["total_cut_templates"],
            holeCount=sum(p["hole_count"] for p in m["pieces"]),
            scores=len(scores),
            laser=checked,
            paper=print_check,
            pdfSHA256=sha256(plans).hexdigest(),
            zipSHA256=sha256(file.read_bytes()).hexdigest(),
        )


def verify_journey(folder, cli):
    folder = Path(folder)
    rows = json.loads((folder / "journey.json").read_bytes())["versions"]
    report = {}
    for name, doc in [
        ("pavilion", pavilion(1)),
        ("terrain", terrain()),
        ("preserved", pavilion(1)),
        ("draft", pavilion(2)),
        ("history", pavilion()),
    ]:
        row, n = rows[name]
        assert row["title"] == doc["name"]
        version = name if name in ("draft", "history") else "approved"
        report[name] = verify_kit(
            folder / "reopen" / (name + ".zip"),
            doc,
            n,
            version,
            cli,
            bed="36x48" if name == "terrain" else "24x36",
            direct=name in ("pavilion", "terrain"),
        )
    assert report["pavilion"] == report["preserved"]
    assert report["draft"]["revision"] == report["pavilion"]["revision"] + 1
    assert len({x["canonicalSHA256"] for x in report.values()}) == 4
    (folder / "geometry.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("cli", type=Path)
    args = parser.parse_args()
    report = verify_journey(args.folder, args.cli)
    print(
        "Verified", len(report), "kits including", sum(len(k["laser"]) for k in report.values()), "AI sheets"
    )
