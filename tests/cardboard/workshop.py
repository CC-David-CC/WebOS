"""Workshop usability, model limits and live WebGL inspection on loopback."""

import re
import time

from playwright.sync_api import expect

from browser import Student, midpoint
from database import counts, subject
from projects import model, rectangle, save_fields, verify_project


def level(a, z):
    a.l("level").fill(str(z))
    a.l("level").press("Enter")
    expect(a.l("level")).to_have_value(str(z))


def pixels(a, name, canvas="viewer-canvas"):
    """Read the actual retained WebGL2 buffer and detect coloured material.

    Ignore WebOS window chrome, canvas labels, the background and the green
    reference lattice. Retain a hash for changes in pose and picking.
    """
    a.page.wait_for_timeout(180)
    a.rendered(canvas)
    sample = a.l(canvas).evaluate("""async c=>{
      const gl=c.getContext('webgl2'), w=gl.drawingBufferWidth, h=gl.drawingBufferHeight;
      const rgb=new Uint8Array(w*h*4);
      gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,rgb);
      let paper=0, selected=0, left=w, right=0, bottom=h, top=0;
      const tiles=[0,0,0];
      for(let i=0;i<rgb.length;i+=4){
        const r=rgb[i],g=rgb[i+1],b=rgb[i+2], x=(i/4)%w,y=Math.floor(i/(4*w));
        if(r-g>10 && g-b>8){
          paper++;
          tiles[y>h*.42?0:(x<w*.5?1:2)]++;
          left=Math.min(left,x);right=Math.max(right,x);bottom=Math.min(bottom,y);top=Math.max(top,y);
        }
        if(g-r>22 && g-b>4) selected++;
      }
      const hash=await crypto.subtle.digest('SHA-256',rgb);
      return {paper,selected,w,h,left,right,top,bottom,tiles,
        sha256:Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('')};
    }""")
    a.metrics.setdefault("frames", {})[name] = sample
    assert sample["paper"] > 150, sample
    return sample


def editor(pw, stack, folder):
    with Student(pw, stack, folder) as a:
        a.sign_in("workshopstudent", True)
        a.launch()
        a.new("Courtyard practice")
        a.hit("help")
        expect(a.l("guide")).to_be_visible()
        a.shot("guide")
        a.page.keyboard.press("Escape")
        a.click(a.cell(0, 0))
        a.cell(0, 0).press("ArrowRight")
        expect(a.cell(1, 0)).to_be_focused()
        a.page.keyboard.press("ArrowDown")
        a.page.keyboard.press("Space")
        expect(a.cell(1, 1)).to_have_attribute("aria-pressed", "true")
        a.page.keyboard.press("Control+z")
        expect(a.cell(1, 1)).to_have_attribute("aria-pressed", "false")
        a.page.keyboard.press("Control+Shift+z")
        expect(a.cell(1, 1)).to_have_attribute("aria-pressed", "true")
        a.page.keyboard.press("Enter")
        a.click(a.cell(0, 0))
        expect(a.l("tile-total")).to_have_text("0")
        a.stroke((0, 1), (15, 1), steps=1)
        expect(a.l("tile-total")).to_have_text("16")
        a.stroke((15, 1), (0, 1), steps=1)
        expect(a.l("tile-total")).to_have_text("0")
        a.tool("fill")
        a.click(a.cell(4, 4))
        expect(a.l("notice")).to_contain_text("Close the outline")
        expect(a.l("tile-total")).to_have_text("0")
        a.tool("outline", 1)
        a.stroke((13, 16), (2, 3))
        a.tool("fill")
        a.click(a.cell(7, 9))
        expect(a.l("tile-total")).to_have_text("168")
        a.tool("select")
        a.click(a.cell(8, 8))
        expect(a.cell(8, 8)).to_have_class(re.compile("selected"))
        a.shot("selected")
        a.click(a.cell(0, 0))
        expect(a.ui.locator("#grid .selected")).to_have_count(0)
        a.hit("add")
        expect(a.ui.locator("#grid .trace")).to_have_count(168)
        a.hit("ghost")
        expect(a.ui.locator("#grid .trace")).to_have_count(0)
        a.hit("ghost")
        a.shot("aligned")
        level(a, 3)
        a.tool("slab")
        a.stroke((4, 7), (9, 11))
        level(a, 0)
        a.hit("repeat")
        a.l("copies-number").fill("4")
        a.hit("duplicate")
        expect(a.l("stack-error")).to_contain_text("Layer 3 is occupied")
        a.l("copies-number").fill("2")
        a.hit("duplicate")
        expect(a.l("level")).to_have_value("2")
        a.tool("outline", 9)
        a.stroke((3, 4), (12, 15))
        a.tool("wall", 9)
        a.stroke((6, 6), (8, 12))  # snap to the dominant axis
        a.tool("window", 4, 3)
        a.stroke((5, 4), (9, 4))
        a.tool("door", 6)
        a.stroke((9, 15), (10, 15))
        a.tool("paint")
        a.hit("configure")
        a.l("name").fill("Garden room")
        a.l("width").fill("10")
        a.hit("create")
        expect(a.l("form-error")).to_contain_text("cells would be lost")
        a.l("width").fill("16")
        a.l("thickness").fill("30")
        a.hit("create")
        expect(a.l("form-error")).to_contain_text("above 12 inches")
        a.l("thickness").fill("5.125")
        a.hit("create")
        expect(a.l("project-title")).to_have_text("Garden room")
        a.page.keyboard.press("Control+s")
        a.saved()
        levels = {z: rectangle(2, 3, 13, 16) for z in range(3)}
        levels[3] = rectangle(4, 7, 9, 11)
        for z in range(2, 11):
            cells = levels.setdefault(z, set())
            cells.update(rectangle(3, 4, 12, 15) - rectangle(4, 5, 11, 14))
            cells.update(rectangle(6, 6, 6, 12))
            if 5 <= z < 9:
                cells.difference_update(rectangle(5, 4, 9, 4))
            if z < 8:
                cells.difference_update(rectangle(9, 15, 10, 15))
        expected = model("Garden room", levels, thickness=5125)
        first = verify_project(a, expected)
        before = pixels(a, "tiled", "tiled-canvas")
        assert min(before["tiles"]) > 800, before
        a.shot("aligned-model")
        a.l("show").select_option("single")
        assert a.rendered("tiled-canvas")[3] == 1
        a.l("show").select_option("through")
        assert a.rendered("tiled-canvas")[3] == 3
        a.l("show").select_option("all")
        total = a.rendered("tiled-canvas")[3]
        assert total > 10
        a.click(a.ui.get_by_test_id("tile-right"))
        expect(a.l("viewer-camera")).to_have_attribute("data-view", "right")
        signatures = set()
        for view in ("iso", "front", "back", "left", "right", "bottom", "top"):
            a.hit("view-" + view)
            expect(a.l("viewer-camera")).to_have_attribute("data-view", view)
            frame = pixels(a, view)
            assert (
                min(frame["left"], frame["bottom"], frame["w"] - frame["right"], frame["h"] - frame["top"]) > 1
            ), frame
            signatures.add(frame["sha256"])
        assert len(signatures) == 7
        a.hit("view-iso")
        a.hit("fullscreen")
        expect(a.l("explorer")).to_have_count(1)
        expect(a.ui.locator("#explorer:fullscreen")).to_have_count(1)
        a.shot("fullscreen")
        a.hit("fullscreen")
        expect(a.ui.locator("#explorer:fullscreen")).to_have_count(0)
        a.hit("layers-single")
        assert a.rendered()[3] == 1
        a.hit("layers-through")
        assert a.rendered()[3] == 3
        a.hit("layers-exploded")
        assert a.rendered()[3] == total
        a.hit("layers-all")
        a.hit("view-top")
        canvas = a.l("viewer-canvas")
        old = pixels(a, "before-pick")
        a.click(canvas)
        expect(a.l("picked")).to_have_text(re.compile("Layer [0-9]+ · X [0-9]+ · Y [0-9]+"))
        picked = pixels(a, "after-pick")
        assert picked["selected"] > old["selected"]
        a.shot("located")
        a.hit("exit")
        expect(a.ui.locator("#grid .selected")).to_have_count(1)
        a.saved()
        a.hit("bigger")
        expect(a.l("fit")).to_have_text("135%")
        a.hit("fit")
        expect(a.l("fit")).to_have_text("Fit")
        a.close()
        a.launch()
        a.open("Garden room")
        assert verify_project(a, expected) == first
        assert sum(op == "project-save" for op, code in a.metrics["operations"]) == 1
        a.close()


def fit(a, label):
    """Vertical scrolling is intentional on short screens. Horizontal clipping is not."""
    a.page.wait_for_timeout(200)
    measured = a.ui.locator("body").evaluate("""body=>{
      const issues=[], visible=e=>!!e.getClientRects().length;
      const describe=e=>e.id||e.dataset.testid||e.className||e.innerText.slice(0,30);
      const modal=body.querySelector('dialog:modal');
      const scope=modal||body;
      const box=el=>el.getBoundingClientRect();
      const controls=Array.from(scope.querySelectorAll('button:not([role=gridcell]), input,select')).filter(visible);
      for(const el of controls){
        const r=box(el);
        if(r.width<10||r.height<10||r.left<-.6||r.right>window.innerWidth+.6)
          issues.push([describe(el),'outside',r.x,r.width]);
        if(el.matches('button:not(#configure,.open-card)') && (el.clientWidth+1<el.scrollWidth||el.clientHeight+1<el.scrollHeight))
          issues.push([describe(el),'clipped',el.clientWidth,el.scrollWidth,el.clientHeight,el.scrollHeight]);
      }
      for(let i=0;i<controls.length;i++){
        const l=box(controls[i]);
        for(const other of controls.slice(i+1)){
          if(controls[i].matches('.open-card')||other.matches('.open-card'))continue;
          const r=box(other),x=Math.min(l.right,r.right)-Math.max(l.left,r.left),
            y=Math.min(l.bottom,r.bottom)-Math.max(l.top,r.top);
          if(x>2 && y>2)issues.push([describe(controls[i]),describe(other),'overlap',x,y]);
        }
      }
      for (const e of scope.querySelectorAll('#studio,.scroll,.bar,#legend,#stats,.section-bar,#board,#kit,#tools,#workspace,#model,.options,.footer,#tabs,#viewer-camera,#shelf-info')){
        if(visible(e) && e.scrollWidth>e.clientWidth+1) issues.push([describe(e),'overflow',e.clientWidth,e.scrollWidth]);
      }
      return {width:innerWidth,height:innerHeight,controls:controls.length,issues};
    }""")
    a.metrics.setdefault("layout", {})[label] = measured
    if measured["issues"]:
        a.shot("problem-" + label)
        print("Layout", label, measured, flush=True)
    return measured


def layout(pw, stack, folder):
    with Student(pw, stack, folder, "phone") as a:
        a.sign_in("screenreview", True)
        a.launch()
        fit(a, "shelf")
        p = a.page
        a.hit("new")
        a.l("name").fill("A garden and an exceptionally long continuous name for the model")
        fit(a, "settings")
        a.hit("create")
        a.unsaved()
        a.tool("outline", 6)
        a.stroke((2, 3), (13, 16))
        a.tool("window", 2, 2)
        a.stroke((4, 3), (7, 3))
        a.save()
        screens = [
            (320, 568),
            (360, 640),
            (390, 844),
            (525, 750),
            (526, 750),
            (690, 860),
            (760, 700),
            (761, 700),
            (820, 1180),
            (844, 390),
            (1024, 768),
            (1280, 720),
        ]
        for page in ("edit", "explore", "make"):
            a.tab(page)
            for width, height in screens:
                p.set_viewport_size(dict(width=width, height=height))
                label = page + f"-{width}x{height}"
                frame = fit(a, label)
                if width in (320, 390, 526, 820, 844, 1280) and not frame["issues"]:
                    a.shot(label)
        a.close()
        issues = {k: v["issues"] for k, v in a.metrics["layout"].items() if v["issues"]}
        assert not issues, issues


def gesture(pw, stack, folder):
    with Student(pw, stack, folder, "phone") as a:
        a.sign_in("gesturestudy", True)
        a.launch()
        a.new("Hands on")
        a.tool("slab", 4)
        a.stroke((2, 2), (13, 17))
        a.save()
        doc = model("Hands on", {z: rectangle(2, 2, 13, 17) for z in range(4)})
        row, n = verify_project(a, doc)
        assert n == 1
        a.hit("bigger")
        a.hit("bigger")
        a.hit("bigger")
        before = a.l("paper").evaluate("el=>[el.scrollLeft,el.scrollTop]")

        def pinch(el, spacing, shift=0):
            cx, cy = midpoint(el)
            a.dispatch("Start", (cx - 23, cy), (cx + 23, cy))
            for k in range(1, 9):
                delta = k * (spacing - 23) / 8
                dx = k * shift / 8
                a.dispatch("Move", (cx - 23 - delta + dx, cy + dx), (cx + 23 + delta + dx, cy + dx))
            a.dispatch("End")
            a.page.wait_for_timeout(300)

        pinch(a.l("paper"), 23, 32)
        after = a.l("paper").evaluate("el=>[el.scrollLeft,el.scrollTop]")
        assert all(l > r >= 0 for l, r in zip(before, after, strict=True)), (before, after)
        assert a.l("board").evaluate("p=>p.scrollTop===0 && p.scrollHeight<=p.clientHeight+1")
        a.shot("touch-pan")
        a.hit("fit")
        pinch(a.l("paper"), 50)
        assert a.l("fit").inner_text().endswith("%")
        zoomed = a.l("paper").evaluate("el=>[el.scrollLeft,el.scrollTop]")
        assert min(zoomed) > 0, zoomed
        a.shot("touch-zoom")
        a.hit("fit")
        a.saved()
        a.tab("views")
        assert a.rendered("tiled-canvas")[3] == 4
        a.tab("explore")
        canvas = a.l("viewer-canvas")
        for navigation in ("orbit", "fly"):
            a.hit("mode-" + navigation)
            before = pixels(a, navigation + "-rest")
            pinch(canvas, 48, -9)
            after = pixels(a, navigation + "-moved")
            assert before["sha256"] != after["sha256"]
            expect(a.l("picked")).to_contain_text("Pick a piece")
            a.shot("touch-" + navigation)
        a.hit("exit")
        a.saved()
        assert verify_project(a, doc) == (row, n)
        a.tab("make")
        a.hit("scoring")
        a.l("score-piece").select_option("L0-P1")
        edge = a.ui.get_by_role("button", name="Score vertical edge 4, 3", exact=True)
        a.click(edge)
        expect(edge).to_have_attribute("aria-pressed", "true")
        expect(a.l("quantity")).to_contain_text("1 score")
        a.shot("touch-score")
        a.click(edge)
        expect(edge).to_have_attribute("aria-pressed", "false")
        a.close()


def limits(pw, stack, folder):
    """Exercise physical boundaries, a large valid stack and safe refusal of oversized work."""
    who = "envelopetest"
    with Student(pw, stack, folder) as a:
        a.sign_in(who, True)
        a.launch()
        a.hit("new")
        a.l("name").fill("Studio envelope")
        a.l("tile").select_option("25400")
        a.hit("create")
        expect(a.l("form-error")).to_contain_text("Use up to 12 cells")
        a.shot("dimension-limit")
        a.l("width").fill("48")
        a.l("depth").fill("48")
        a.l("tile").select_option("6350")
        a.l("thickness").fill("0.001")
        a.hit("create")
        a.unsaved()
        a.tool("slab", 4096)
        start = time.monotonic()
        a.stroke((0, 0), (47, 47))
        expect(a.l("notice")).to_contain_text("250,000 cells")
        elapsed = time.monotonic() - start
        expect(a.l("tile-total")).to_have_text("0")
        expect(a.l("undo")).to_be_disabled()
        a.shot("work-limit")
        assert not a.request("project-list", {"after": None})["projects"]
        a.tool("slab", 1)
        a.stroke((0, 0), (47, 47))
        expect(a.l("tile-total")).to_have_text("2304")
        a.hit("repeat")
        a.l("copies-number").fill("150")
        a.hit("duplicate")
        expect(a.l("stack-error")).to_contain_text("250,000 cells")
        a.l("copies-number").fill("12")
        start = time.monotonic()
        a.hit("duplicate")
        expect(a.l("tile-total")).to_have_text("29952")
        assert a.rendered("tiled-canvas")[3] == 13
        repeat_time = time.monotonic() - start
        a.shot("full-footprint")
        a.hit("undo")
        expect(a.l("tile-total")).to_have_text("2304")
        a.hit("redo")
        level(a, 304799)
        a.tool("wall", 2)
        a.stroke((4, 5), (6, 5))
        expect(a.l("notice")).to_contain_text("Choose a whole number")
        expect(a.l("tile-total")).to_have_text("29952")
        a.tool("paint")
        a.click(a.cell(47, 47))
        expect(a.l("elevation")).to_have_text("304.8 mm high")
        a.save()
        material = rectangle(0, 0, 47, 47)
        doc = model(
            "Studio envelope",
            {**dict.fromkeys(range(13), material), 304799: {(47, 47)}},
            width=48,
            depth=48,
            side=6350,
            thickness=1,
        )
        row, n = verify_project(a, doc)
        assert n == 1
        person = subject(stack, who)
        before = counts(stack, person)
        # The server enforces the same physical boundary independently.
        invalid = [
            dict(doc, width_cells=49),
            dict(doc, depth_cells=49),
            dict(doc, tile_size_um=6349),
            dict(doc, thickness_um=2),
            dict(doc, layers={"304800": [[0, 0]]}),
            dict(doc, layers={"304799": [[48, 47]]}),
            dict(doc, layers={"0": [[1, 2], [1, 2]]}),
            dict(doc, layers={"0": [[True, 1]]}),
            dict(doc, layers={"0": [[1, 1.25]]}),
            # Signed writes must not replace this valid study with one that
            # the grid cannot reopen. All three fit the physical envelope.
            dict(doc, layers={str(i): [[1, 1]] for i in range(4097)}),
            dict(doc, layers={str(i): [[p, p] for p in range(5)] for i in range(3300)}),
            dict(doc, layers={str(i): doc["layers"]["0"] for i in range(109)}),
        ]
        with a.faults("project-save"):
            for case in invalid:
                a.request("project-save", save_fields(case, row), status=403)
        assert counts(stack, person) == before
        a.close()
        a.launch()
        a.open("Studio envelope")
        expect(a.l("level")).to_have_value("304799")
        expect(a.cell(47, 47)).to_have_attribute("aria-pressed", "true")
        assert verify_project(a, doc) == (row, 1)
        a.close()
        a.metrics.update(
            rejectedEdits=3,
            invalidWrites=len(invalid),
            refusalSeconds=elapsed,
            repeatedCells=29952,
            repeatSeconds=repeat_time,
        )
