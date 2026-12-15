"""Cross-check downloaded AI documents in the unchanged VectorCraft web engine."""

import time
from base64 import b64encode
from hashlib import sha256
from pathlib import Path

from browser import Student, write_result
from verify_exports import reopen_ai


def compare(pw, stack, folder, files, cli, *, unmarked=()):
    """Compatibility check outside the student journey. No Cardboard app bridge."""
    docs = {}
    assert files
    with Student(pw, stack, folder) as a:
        page = a.page
        page.set_default_timeout(90000)
        page.goto(stack.origin + "/vectorcraft/index.html?renderer=webgl")
        page.locator("canvas").first.wait_for()
        end = time.monotonic() + 90
        while not page.evaluate("typeof window.vectorcraft?.openFile==='function'"):
            assert time.monotonic() < end, "VectorCraft did not finish loading"
            page.wait_for_timeout(180)
        for file in sorted(files):
            data = file.read_bytes()
            expected = reopen_ai(data, cli)
            names = ["Laser Cut", "Laser Score"]
            if file.name not in unmarked:
                names.append("Assembly Labels")
            assert [layer["name"] for layer in expected["layers"]] == names
            print("Opening in VectorCraft web", file.name, flush=True)
            opened = page.evaluate(
                """async ([name,data])=>window.vectorcraft.openFile(
                name,Uint8Array.from(atob(data),c=>c.charCodeAt(0)))""",
                [file.name, b64encode(data).decode("ascii")],
            )
            assert opened
            # The engine reads into an inbox on its next frame. Compare the
            # whole editable layer tree, including anchors, widths and colors.
            end = time.monotonic() + 18
            while True:
                page.wait_for_timeout(250)
                actual = page.evaluate("""async()=>window.vectorcraft.execute("document.json",{})""")
                if actual["layers"] == expected["layers"] or time.monotonic() >= end:
                    break
            for key in ("layers", "artboards", "color_mode", "images"):
                assert actual[key] == expected[key], (file, key)
            assert not actual["images"]
            page.keyboard.press("Control+a")
            a.shot(file.stem, 560)
            docs[file.name] = dict(
                sha256=sha256(data).hexdigest(),
                artboard=actual["artboards"][0]["rect"],
                layers={l["name"]: len(l["kind"]["children"]) for l in actual["layers"]},
                editableTreesMatch=True,
            )
    write_result(Path(folder) / "vectorcraft.json", docs)
