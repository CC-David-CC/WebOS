"""Run the graphics checks against the actual workshop, never a standalone canvas demo."""

import re

from playwright.sync_api import expect

MODES = ("blocked", "denied", "partial", "unavailable", "loss")


def flags(mode):
    if mode == "blocked":
        return ["--disable-webgl"]
    return ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"]


def restrict(ctx, mode):
    if mode not in ("denied", "partial", "unavailable"):
        return
    # Scope injected browser faults to the model views. A denial on only the
    # second canvas is possible even if a standalone capability probe succeeds.
    ctx.add_init_script(
        """(() => {
            const mode = '%s';
            const get = HTMLCanvasElement.prototype.getContext;
            HTMLCanvasElement.prototype.getContext = function(type, ...opts) {
                const model = ['viewer-canvas', 'tiled-canvas'].includes(this.id);
                if (model && mode === 'unavailable') return null;
                if (model && type === 'webgl2') {
                    if (mode === 'partial' && this.id === 'viewer-canvas') return null;
                    if (mode === 'denied') throw new DOMException('Denied by test', 'SecurityError');
                }
                return get.call(this, type, ...opts);
            };
        })()""" % mode
    )


def assert_picture(canvas, status, backend):
    expect(canvas).to_have_attribute("data-renderer", backend)
    expect(status).to_have_attribute("data-renderer", backend)
    if backend == "none":
        expect(status).to_have_text("Preview off")
        message = canvas.locator("xpath=following-sibling::*[1]")
        expect(message).to_be_visible()
        expect(message).to_contain_text("save and export")
        return
    expect(status).to_have_text("Ready" if backend == "webgl2" else "CPU preview")
    # Read the composited image, including the overlay if this is a lost
    # context. A ready label alone does not establish that a model is visible.
    assert canvas.evaluate(
        """canvas => {
            const overlay = canvas.parentElement.querySelector('.preview-recovery');
            if (overlay && getComputedStyle(overlay).pointerEvents !== 'none') return false;
            const probe = document.createElement('canvas');
            probe.width = 360; probe.height = 240;
            const ctx = probe.getContext('2d');
            ctx.drawImage(overlay || canvas,0,0,360,240);
            const pixels = ctx.getImageData(0,0,360,240).data;
            let cardboard = 0;
            for (let i=0; i<pixels.length; i+=4)
                if (pixels[i]>pixels[i+2]+30 && pixels[i+3]) cardboard++;
            return cardboard > 40;
        }"""
    )


def lose(canvas, status):
    assert_picture(canvas, status, "webgl2")
    canvas.evaluate(
        """el => {
            el.loss = el.getContext('webgl2').getExtension('WEBGL_lose_context');
            if (!el.loss) throw Error('Browser cannot exercise WebGL loss');
            el.loss.loseContext();
        }"""
    )
    assert_picture(canvas, status, "canvas2d")
    expect(canvas.locator("..").locator(".preview-recovery")).to_have_count(1)


def restore(canvas, status):
    canvas.evaluate("el => el.loss.restoreContext()")
    assert_picture(canvas, status, "webgl2")
    expect(canvas.locator("..").locator(".preview-recovery")).to_have_count(0)


def check(ui, mode, cells):
    tiled, badge = ui.locator("#tiled-canvas"), ui.locator("#render-status")
    expect(tiled).to_be_visible()
    backend = "none" if mode == "unavailable" else "canvas2d"
    if mode == "loss":
        lose(tiled, badge)
    assert_picture(tiled, badge, "webgl2" if mode == "partial" else backend)
    # Editing and history must remain usable before a context is restored.
    ui.locator("#undo").click()
    expect(ui.locator("#tile-total")).to_have_text("84")
    ui.locator("#redo").click()
    expect(ui.locator("#tile-total")).to_have_text(str(cells))
    ui.locator("#expand").click()
    canvas, status = ui.locator("#viewer-canvas"), ui.locator("#explorer-render-status")
    expect(canvas).to_be_visible()
    if mode == "loss":
        lose(canvas, status)
    assert_picture(canvas, status, backend)
    if backend != "none":
        for angle in ("left", "back", "bottom", "top"):
            before = canvas.get_attribute("data-render-version")
            ui.locator("#view-" + angle).click()
            expect(canvas).not_to_have_attribute("data-render-version", before)
            assert_picture(canvas, status, backend)
        # Select a rendered piece using the original canvas, even if a
        # temporary overlay is displaying the model after WebGL loss.
        target = canvas.evaluate(
            """c => {
                const source = c.parentElement.querySelector('.preview-recovery') || c;
                const ctx = source.getContext('2d');
                const {width:w, height:h} = source;
                const pixels = ctx.getImageData(0,0,w,h).data;
                for (let y=2; y<h-2; y++) for (let x=2; x<w-2; x++) {
                    const i=y*w+x;
                    if ([i,i-2*w,i+2*w,i-2,i+2].every(j=>pixels[4*j]>pixels[4*j+2]+45))
                        return {x:(x+.5)*c.clientWidth/w, y:(y+.5)*c.clientHeight/h};
                }
                throw Error('No visible surface');
            }"""
        )
        canvas.click(position=target)
        expect(ui.locator("#picked")).to_have_text(re.compile(r"Layer 2 · X \d+ · Y \d+"))
    if mode == "loss":
        ui.locator("#reset").click()
        restore(canvas, status)
    ui.locator("#exit").click()
    expect(tiled).to_be_visible()
    if mode == "loss":
        restore(tiled, badge)
    expect(ui.locator("#tile-total")).to_have_text(str(cells))
    print("Graphics check passed", mode, flush=True)
