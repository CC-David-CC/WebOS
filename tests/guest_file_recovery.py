"""Test the guest file warning in a disposable, anonymous Desktop context.

Run python tests/guest_file_recovery.py --origin http://127.0.0.1:8000
with Playwright, Chromium and an assembled WebOS development viewer.
"""
import argparse
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def check_guest_recovery(page, touch):
    def activate(target):
        if touch:
            target.tap()
        else:
            target.click()

    def button(parent, label):
        return parent.get_by_role('button', name=label, exact=True).first

    def warns():
        return page.evaluate("() => !dispatchEvent(new Event('beforeunload', {cancelable: true}))")

    account = page.locator('.panel .account').first
    expect(account).to_be_visible(timeout=21000)
    assert not warns()
    activate(page.locator('.panel .app-menu-button').first)
    for depth, name in enumerate(['System Tools', 'Files']):
        pane = page.locator(f'.menu-pane[data-depth="{depth}"]')
        item = pane.get_by_role('menuitem', name=name, exact=True)
        if touch:
            item.tap()
        else:
            item.press('Enter')

    files = page.locator('.window:has(.webos-files-browser)')
    expect(files).to_contain_text('This browser tab')
    assert not warns()
    name = 'Guest report.txt'
    contents = b'The guest report should remain available after cancellation.'
    with page.expect_file_chooser() as picker:
        activate(button(files, 'Upload'))
    picker.value.set_files(dict(name=name, mimeType='text/plain', buffer=contents))
    entry = files.get_by_text(name, exact=True).first
    expect(entry).to_be_visible()
    expect(files.locator('.webos-files-browser')).to_have_attribute('aria-busy', 'false')
    activate(files.locator(':scope > .window-caption button[aria-label=Minimize]'))
    assert warns()
    dialog = page.get_by_role('dialog', name='End guest session?')
    for choice in ['Keep working', 'Escape', 'Open Files']:
        if not button(page, 'End session').is_visible():
            activate(account)
        activate(button(page, 'End session'))
        expect(dialog).to_contain_text('discard 1 file stored in this tab')
        expect(button(dialog, 'Keep working')).to_be_focused()
        if choice == 'Escape':
            page.keyboard.press('Escape')
        else:
            activate(button(dialog, choice))
        expect(dialog).to_have_count(0)
        assert warns()
    expect(files).to_have_count(1)
    expect(entry).to_be_visible()
    activate(entry)
    with page.expect_download() as download:
        activate(button(files, 'Download'))
    assert download.value.path().read_bytes() == contents


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--origin', required=True)
    origin = parser.parse_args().origin.rstrip('/')
    assert urlsplit(origin).scheme in ('http', 'https')
    with sync_playwright() as playwright:
        with playwright.chromium.launch(args=[
            '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'
        ]) as browser:
            for width, height in [(1366, 810), (390, 844), (820, 1040)]:
                mobile = width < 850
                context = browser.new_context(
                    viewport={'width': width, 'height': height}, service_workers='block',
                    has_touch=mobile, is_mobile=mobile, accept_downloads=True,
                )
                try:
                    context.route('**/*', lambda route: route.continue_()
                                  if route.request.url.startswith(origin + '/') else route.abort())
                    page = context.new_page()
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.goto(origin + '/', wait_until='domcontentloaded')
                    check_guest_recovery(page, mobile)
                    assert not errors, errors
                    print(f'PASS {width} × {height}')
                finally:
                    context.close()
