"""Browser regressions for the public Desktop build. Use a fresh anonymous test page.

Install Python Playwright and its Chromium browser, then run
python tests/guest_first_minute.py --origin http://127.0.0.1:8000
against an assembled test viewer with the shared point forecast service.
Automatic third-party tile requests are deliberately blocked.
"""

import argparse
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def check_guest_desktop(page, touch):
    """The caller must supply a freshly opened disposable guest page."""
    def activate(target):
        if touch:
            target.tap()
        else:
            target.click()

    def button(target, name):
        return target.get_by_role('button', name=name, exact=True).first

    def open_menu(*labels):
        activate(page.locator('.panel .app-menu-button').first)
        for depth, text in enumerate(labels):
            pane = page.locator(f'.menu-pane[data-depth="{depth}"]')
            item = pane.get_by_role('menuitem', name=text, exact=True)
            if touch:
                item.tap()
            else:
                item.press('Enter')

    def close_window(window):
        activate(window.locator(':scope > .window-caption .window-controls [aria-label="Close"]'))
        window.wait_for(state='detached')

    def expect_desktop():
        expect(page.locator('.panel .app-menu-button').first).to_be_visible(timeout=25000)
        expect(page.locator('.window:visible')).to_have_count(0)
        assert page.evaluate(r'''() => !performance.getEntriesByType('resource').some(
          r => /\/assets\/desktop\/apps\/weather(?:-maps)?\//.test(r.name))''')

    expect_desktop()
    page.reload(wait_until='domcontentloaded')
    expect_desktop()
    open_menu('Weather & Maps', 'Weather Maps')
    maps = page.locator('.window:has(.isobar-content[data-state="ready"])')
    maps.wait_for(timeout=25000)
    expect(maps).to_have_count(1)
    toggle = maps.locator('#view-toggle')
    expect(toggle).to_be_enabled(timeout=15000)
    if toggle.inner_text() == 'Flat map':
        activate(toggle)
    expect(toggle).to_have_text('3D globe')
    if touch:
        toggle.tap(trial=True)  # The phone layer panel previously covered this button.
    if page.viewport_size['width'] > 640:
        # A center tap on Zoom out used to hit the tablet resize handle.
        for label in ['Zoom in', 'Zoom out']:
            activate(maps.get_by_role('button', name=label, exact=True).filter(visible=True).first)
            expect(maps.locator('#map.leaflet-zoom-anim')).to_have_count(0)
    place = maps.locator('#place-input')
    place.fill('33.749, -84.388')
    activate(maps.locator('#place-results button').first)
    maps.locator('#strip-days li').first.wait_for(timeout=15000)
    expect(maps.locator('#strip-source')).not_to_be_empty()
    expect(page.locator('.isobar-content')).to_have_count(1)
    close_window(maps)

    open_menu('Help')
    help_window = page.locator('.window:has(.help-content)')
    guide = help_window.locator('.help-content')
    search = guide.get_by_role('searchbox')
    search.fill('unknownzzz')
    expect(guide.get_by_role('status')).to_contain_text('No guide found')
    activate(button(guide, 'Clear search'))
    expect(search).to_be_focused()
    search.fill('download files')
    activate(guide.locator('details:visible summary'))
    expect(guide.locator('details[open]')).to_contain_text('Guest files are temporary')
    activate(button(guide, 'Open Files'))
    files = page.locator('.window:has(.webos-files-browser)')
    expect(files).to_contain_text('This browser tab')
    close_window(files)
    if not help_window.is_visible():
        activate(page.locator('.tasks .task[data-app=help]'))
        activate(page.locator('.task-popup button[data-window-id]').first)
    expect(search).to_have_value('download files')
    close_window(help_window)

    open_menu('Crafts', 'Stitch Converter (tsembroidery)')
    window = page.locator('.window:has(.stitch-converter)')
    design = window.locator('.stitch-converter')
    status = design.locator('.app-status')
    activate(button(design, 'Heart example'))
    expect(status).to_contain_text('Preview ready')
    size = design.get_by_role('spinbutton')
    size.fill('9')
    activate(button(design, 'Create stitch preview'))
    expect(status).to_contain_text('10–300')
    activate(button(design, 'Heart example'))
    activate(button(page, 'Keep editing'))
    expect(size).to_have_value('9')
    size.fill('60')
    activate(button(design, 'Create stitch preview'))
    expect(status).to_contain_text('Preview ready')
    for command, path in [('Save artwork', '/Artwork.stitch.svg'), ('Save machine file', '/Design.pes')]:
        activate(button(design, command))
        expect(status).to_contain_text(path + ' in this tab')
        expect(status).not_to_contain_text('server')
    close_window(window)
    open_menu('System Tools', 'Files')
    files = page.locator('.window:has(.webos-files-browser)')
    expect(files.get_by_text('Design.pes', exact=True)).to_be_visible()
    expect(files.locator('.webos-files-browser')).to_have_attribute('aria-busy', 'false')
    activate(files.get_by_text('Artwork.stitch.svg', exact=True))
    activate(button(files, 'Open'))
    expect(size).to_have_value('60')
    expect(status).to_contain_text('Preview ready')
    close_window(window)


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
                    has_touch=mobile, is_mobile=mobile, accept_downloads=False,
                )
                try:
                    context.route('**/*', lambda route: route.continue_()
                                  if route.request.url.startswith(origin + '/') else route.abort())
                    page = context.new_page()
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.goto(origin + '/', wait_until='domcontentloaded')
                    check_guest_desktop(page, mobile)
                    assert not errors, errors
                    print(f'PASS {width} × {height}')
                finally:
                    context.close()
