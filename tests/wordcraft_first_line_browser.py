"""Exercise the optimized WordCraft engine in a fresh guest tab on a local viewer."""
import base64
import io
import os
import time
from urllib.parse import urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from browser_poll import wait_for_result


def check(context, origin, phone):
    errors = []

    def local_only(route):
        request = route.request
        if request.method != 'GET' or not request.url.startswith(origin + '/'):
            errors.append('unexpected request')
            return route.abort()
        path = urlsplit(request.url).path
        if path == '/config.json':
            return route.fulfill(json={
                'identity': dict(mode='server', apiBase='/api/v1', issuer=origin, authorityKeys=[]),
                'accounts': dict(actions=['register', 'signin']),
                'desktopLifecycle': dict(version='codi-desktop-lifecycle/1', statusPath='/api/v1/desktop-status'),
            })
        if path == '/api/v1/desktop-status':
            return route.fulfill(json=dict(version='codi-desktop-status/1', epoch='1' * 36,
                                           maintenance=None, serverTime=int(time.time())))
        return route.continue_()

    context.route('**/*', local_only)
    context.route_web_socket('**/*', lambda ws: ws.close())
    page = context.new_page()
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.set_default_timeout(60_000)
    page.goto(origin + '/', wait_until='domcontentloaded')
    page.locator('.panel .app-menu-button').first.click()
    for depth, item in enumerate(['Office', 'WordCraft']):
        pane = page.locator(f'.menu-pane[data-depth="{depth}"]')
        pane.get_by_role('menuitem', name=item, exact=True).press('Enter')
    editor = page.locator('.window[data-app-id="wordcraft"]')
    status = editor.locator('.webos-wordcraft-status')
    expect(status).to_contain_text('New temporary', timeout=120_000)
    warning = editor.locator('.webos-wordcraft-tab-warning')
    expect(warning).to_be_visible()
    assert warning.evaluate('e => e.scrollWidth <= e.clientWidth && e.scrollHeight <= e.clientHeight')
    editor.locator('iframe').evaluate("""frame => {
      window.savedPackages = [];
      window.addEventListener('message', e => {
        if (e.source !== frame.contentWindow || e.origin !== location.origin) return;
        const data = e.data;
        if (data?.bytes instanceof ArrayBuffer && data.operation?.startsWith('file.save')) {
          window.savedPackages.push(btoa(Array.from(new Uint8Array(data.bytes),
            byte => String.fromCharCode(byte)).join('')));
        }
      }, true);
    }""")
    canvas = editor.frame_locator('iframe').locator('canvas')
    rect = canvas.bounding_box()
    size, sheet = canvas.evaluate("""async () => {
      const ui = await wordcraft.uiInspect();
      return [ui.window, ui.pages[0]];
    }""")
    x = rect['x'] + min(sheet[0] + sheet[2] * .28, size[0] * .6) * rect['width'] / size[0]
    y = rect['y'] + min(sheet[1] + sheet[3] * .19, size[1] * .63) * rect['height'] / size[1]
    # Reproduce the real race without sleeping between keystrokes. Hold only
    # animation callbacks in the engine frame, leaving native input untouched.
    canvas.evaluate("""() => new Promise(resolve => {
      const raf = requestAnimationFrame.bind(window);
      const pending = [];
      window.requestAnimationFrame = cb => { pending.push(cb); return 0; };
      window.nextPaint = () => new Promise(done => raf(ts => {
        pending.splice(0).forEach(fn => fn(ts));
        done();
      }));
      window.resumePaint = () => {
        window.requestAnimationFrame = raf;
        pending.splice(0).forEach(fn => raf(fn));
      };
      raf(() => raf(() => resolve()));
    })""")
    try:
        if phone:
            page.touchscreen.tap(x, y)
        else:
            page.mouse.click(x, y)
        for batch in ('Café costs', ' A B', ' C D'):
            page.keyboard.type(batch, delay=0)
            canvas.evaluate('() => nextPaint()')
    finally:
        canvas.evaluate('() => resumePaint()')
    expected = 'Café costs A B C D'
    wait_for_result(page, """async () => {
      const frame = document.querySelector('.window[data-app-id="wordcraft"] iframe');
      const api = frame.contentWindow.wordcraft;
      return (await api.request('engine.execute', {command:'document.text', params:{}})).text.includes('C D');
    }""")
    if phone:
        canvas.tap(position={'x': 59, 'y': 12})
    else:
        page.keyboard.press('F12')
    dialog = editor.locator('dialog[data-kind="path"]')
    dialog.locator('input').fill('First line.docx')
    dialog.get_by_role('button', name='Save', exact=True).click()
    expect(status).to_contain_text('Saved in this tab: First line.docx', timeout=45_000)
    expect(warning).to_be_visible()
    encoded, = page.evaluate('() => savedPackages')
    with ZipFile(io.BytesIO(base64.b64decode(encoded))) as docx:
        root = ElementTree.fromstring(docx.read('word/document.xml'))
    paragraph = root.find('.//{*}p')
    actual = ''.join(node.text or '' for node in paragraph.findall('.//{*}t'))
    assert actual == expected, (actual, expected)
    assert not errors, errors


if __name__ == '__main__':
    origin = os.environ['WEBOS_VIEWER_ORIGIN'].rstrip('/')
    url = urlsplit(origin)
    if not __debug__ or url.scheme != 'http' or url.hostname != '127.0.0.1' or origin != f'http://127.0.0.1:{url.port}':
        raise ValueError('Use an isolated HTTP viewer on 127.0.0.1 with a port.')
    with sync_playwright() as driver:
        browser = driver.chromium.launch(args=['--enable-unsafe-swiftshader', '--use-angle=swiftshader',
                                               '--disable-background-networking',
                                               '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'])
        try:
            for width in (390, 1366):
                mobile = width == 390
                ctx = browser.new_context(viewport=dict(width=width, height=844), has_touch=mobile,
                                          is_mobile=mobile, service_workers='block')
                try:
                    check(ctx, origin, mobile)
                    print('PASS WordCraft first line and saved XML', width)
                finally:
                    ctx.close()
        finally:
            browser.close()
