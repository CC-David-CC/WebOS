"""Check guest Save As, the selected name and copy contents in an assembled viewer.

Run python tests/guest_text_copy.py --origin http://127.0.0.1:8000
with Playwright and Chromium. Each check gets a fresh anonymous context.
"""
import argparse
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def check_guest_copy(page, touch):
    def activate(control):
        if touch:
            control.tap()
        else:
            control.click()

    def button(window, name):
        return window.get_by_role('button', name=name, exact=True).first

    def open_app(category, name, app_id):
        activate(page.locator('.panel .app-menu-button').first)
        for depth, label in enumerate([category, name]):
            pane = page.locator(f'.menu-pane[data-depth="{depth}"]')
            item = pane.get_by_role('menuitem', name=label, exact=True)
            if touch:
                item.tap()
            else:
                item.press('Enter')
        return page.locator(f'.window[data-app-id="{app_id}"]')

    editor = open_app('Office', 'Text Editor (CodeMirror 6)', 'text')
    surface = editor.locator('.cm-content')
    status = editor.locator('.webos-text-status')
    dialog = editor.get_by_role('dialog')
    path = dialog.get_by_role('textbox')
    source = 'Team meeting notes.txt'
    copy = 'Team meeting notes - copy.txt'
    activate(surface)
    page.keyboard.insert_text('Meeting at 10')
    activate(button(editor, 'Save As'))
    path.fill(source)
    activate(button(dialog, 'Save'))
    expect(status).to_contain_text('Saved to temporary Files')
    activate(surface)
    page.keyboard.press('Control+End')
    page.keyboard.insert_text(' tomorrow')
    expect(status).to_contain_text('Unsaved changes')
    activate(button(editor, 'Save As'))
    expect(path).to_have_value(copy)
    path.fill(source.removesuffix('.txt'))
    activate(button(dialog, 'Save'))
    expect(status).to_contain_text('Choose a different name or folder')
    activate(button(editor, 'Save As'))
    expect(path).to_have_value(copy)
    activate(button(dialog, 'Save'))
    expect(status).to_contain_text('Saved to temporary Files')
    activate(editor.locator(':scope > .window-caption button[aria-label=Close]'))
    files = open_app('System Tools', 'Files', 'files')
    expect(files.locator('.webos-files-sync-label')).to_have_count(0)
    for name, content in [(source, b'Meeting at 10'), (copy, b'Meeting at 10 tomorrow')]:
        activate(files.get_by_text(name, exact=True).first)
        expect(files.locator('.webos-files-selected')).to_have_text('Selected ' + name)
        for action in ('Download', 'Move', 'Rename'):
            expect(button(files, action).locator('[data-chonky-toolbar-label]')).to_be_visible()
        with page.expect_download() as result:
            activate(button(files, 'Download'))
        assert result.value.suggested_filename == name
        assert result.value.path().read_bytes() == content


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
                    check_guest_copy(page, mobile)
                    assert not errors, errors
                    print(f'PASS {width} × {height}')
                finally:
                    context.close()
