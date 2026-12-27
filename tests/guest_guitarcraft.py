"""Exercise anonymous GuitarCraft in a fresh disposable WebOS browser."""
import argparse
import os
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def check(page, *, touch=False, open_with=True):
    """Use the same launcher, file picker, and Files controls as a person."""
    def press(control):
        if touch:
            control.tap()
        else:
            control.click()

    def button(scope, name):
        return scope.get_by_role('button', name=name, exact=True).first

    def launch(category, label):
        press(page.locator('.panel .app-menu-button').first)
        for index, name in enumerate([category, label]):
            pane = page.locator(f'.menu-pane[data-depth="{index}"]')
            item = pane.get_by_role('menuitem', name=name, exact=True)
            if touch:
                item.tap()
            else:
                item.press('Enter')

    # Wait on the UI. Production CSP disallows Playwright's in-page eval polling.
    expect(page.locator('.account-label:visible').first).to_have_text('Anon', timeout=35000)
    expect(page.locator('.panel .app-menu-button').first).to_be_enabled(timeout=35000)
    if not page.evaluate("""() => typeof currentSession === 'object' &&
        currentSession?.public?.kind === 'anonymous' &&
        !document.documentElement.classList.contains('login-required')"""):
        raise RuntimeError('Expected a fresh anonymous WebOS desktop')
    launch('Audio Tools', 'GuitarCraft')
    editor = page.locator('.window[data-app-id="guitarcraft"]').last
    score = editor.locator('.book img').first
    score.evaluate('e => e.decode()')
    press(editor.locator('.fret[data-fret="3"]').first)
    expect(editor.locator('.location')).to_contain_text('Fret 3')
    press(button(editor, 'Undo'))
    expect(editor.locator('.location')).not_to_contain_text('Fret 3')
    press(button(editor, 'Redo'))
    expect(editor.locator('.location')).to_contain_text('Fret 3')
    press(button(editor, 'Save'))
    press(button(page, 'Use this folder'))
    modal = page.get_by_role('dialog').last
    modal.get_by_role('textbox').fill('Practice.gp')
    press(button(modal, 'Save'))
    title = editor.locator('.caption-text')
    expect(title).to_have_text('Practice.gp — GuitarCraft')
    press(button(editor, 'Open'))
    press(page.get_by_role('dialog').get_by_text('Practice.gp').first)
    expect(editor.locator('.editor')).to_have_attribute('aria-busy', 'false')
    expect(editor.locator('.location')).to_contain_text('Fret 3')
    press(button(editor, 'Play'))
    press(button(editor, 'Stop'))
    expect(button(editor, 'Play')).to_be_enabled()
    expect(editor.locator('[role=alert]:visible')).to_have_count(0)
    if open_with:
        page.evaluate("""async () => {
          const desktop = desktopLab.surfaces.get('Desktop');
          await desktop.requestWindowClose(desktop.windows.find(w=>w.app==='guitarcraft'));
        }""")
        expect(editor).to_have_count(0)
        launch('System Tools', 'Files')
        files = page.locator('.window[data-app-id="files"]').last
        press(files.get_by_text('Practice.gp', exact=True).first)
        press(files.get_by_text('Open With…').first)
        expect(modal.get_by_role('radio', name='OxiGuitar')).to_be_checked()
        press(modal.get_by_role('radio', name='GuitarCraft'))
        press(button(modal, 'Open'))
        score.evaluate('e => e.decode()')
        expect(title).to_have_text('Practice.gp — GuitarCraft')
        expect(editor.locator('.location')).to_contain_text('Fret 3')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--origin', required=True)
    parser.add_argument('--chromium', default=os.environ.get('WEBOS_CHROMIUM'))
    args = parser.parse_args()
    url = urlsplit(args.origin)
    if (url.scheme not in ('http', 'https') or not url.hostname or url.username is not None or
            url.path not in ('', '/') or url.query or url.fragment):
        parser.error('Give the WebOS origin without a path or credentials')
    origin = args.origin.rstrip('/') + '/'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(chromium_sandbox=True, executable_path=args.chromium, headless=True)
        try:
            for width in (1366, 390, 820):
                mobile = width < 850
                ctx = browser.new_context(viewport={'width': width, 'height': 850}, service_workers='block',
                                          has_touch=mobile, is_mobile=mobile, accept_downloads=False)
                try:
                    ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(origin) else r.abort())
                    page = ctx.new_page()
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.goto(origin, wait_until='domcontentloaded')
                    check(page, touch=mobile, open_with=not mobile)
                    if errors:
                        raise RuntimeError(errors)
                    print('GuitarCraft guest passed', width)
                finally:
                    ctx.close()
        finally:
            browser.close()


if __name__ == '__main__':
    main()
