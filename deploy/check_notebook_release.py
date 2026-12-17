"""Check the active Notebook bundle against its Caddy candidate or a fresh live browser."""
import argparse
import hashlib
import json
from pathlib import Path
import time
from urllib.parse import urlsplit

from viewer_notebook_policy import with_notebook_runtime


REGISTRY = 'assets/desktop/apps.json'
LAB = 'node_modules/jupyterlite/lab/index.html'
SITE = 'https://ksu.codes'


def checked_notebook(public):
    """Resolve the current launcher only. A previous bundle may still be present."""
    manifest = (public / 'viewer-release.json').read_bytes()
    records = json.loads(manifest)['files']

    def check(relative):
        entry, = (record for record in records if record['path'] == relative)
        data = (public / relative).read_bytes()
        if len(data) != entry['bytes'] or hashlib.sha256(data).hexdigest() != entry['sha256']:
            raise ValueError(f'Viewer manifest mismatch for {relative}')
        return data

    registry = json.loads(check(REGISTRY))
    app, = (entry for entry in registry['apps'] if entry['id'] == 'notebook')
    bundle = app['bundleSHA256']
    if len(bundle) != 64 or set(bundle) - set('0123456789abcdef'):
        raise ValueError('Unexpected Notebook bundle name')
    directory = f'assets/desktop/apps/notebook/{bundle}/'
    if app['path'] != directory + 'index.mjs':
        raise ValueError('Notebook entry points at a different bundle')
    for name in ('index.mjs', LAB):
        data = check(directory + name)
        info = app['files'][name]
        if len(data) != info['bytes'] or hashlib.sha256(data).hexdigest() != info['sha256']:
            raise ValueError(f'Notebook registry mismatch for {name}')
    return registry, directory + LAB, hashlib.sha256(manifest).hexdigest()


def check_config(config, registry):
    if with_notebook_runtime(config, registry) != config:
        raise ValueError('Missing current JupyterLite runtime. Apply viewer_notebook_policy.py before switching.')


def check_browser(lab, version):
    """Start the built-in guest example, without executing a cell or opening an account."""
    from playwright.sync_api import sync_playwright, expect

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            context = browser.new_context(viewport={'width': 1440, 'height': 900})
            response = context.request.get(SITE + '/viewer-release.json', max_redirects=0)
            if response.status != 200 or hashlib.sha256(response.body()).hexdigest() != version:
                raise ValueError('The live viewer differs from the local manifest')
            page = context.new_page()
            page.goto(SITE + '/', wait_until='domcontentloaded')
            expect(page.get_by_role('button', name='Session: Anon', exact=True)).to_be_visible(timeout=30000)
            page.locator('.panel .app-menu-button').first.click()
            start = time.monotonic()
            page.get_by_role('menuitem', name='Programming', exact=True).click()
            page.get_by_role('menuitem', name='Python Notebook (JupyterLite + Pyodide)', exact=True).click()
            window = page.locator('.window[data-app-id="notebook"]')
            expect(window).to_be_visible()
            expect(window.locator('.app-status').first).to_contain_text(
                'Browser Python notebook ready.', timeout=150000)
            frame = window.locator('iframe[title="JupyterLite"]')
            expect(frame).to_be_visible()
            url = urlsplit(frame.evaluate('node => node.src'))
            if (url.scheme, url.netloc, url.path) != ('https', 'ksu.codes', '/' + lab):
                raise ValueError('Unexpected Notebook frame')
            ready = frame.content_frame.locator('body').evaluate("""() => {
                const context = window.jupyterapp?.shell.currentWidget?.sessionContext;
                const kernel = context?.session?.kernel;
                return kernel?.name === 'python' && kernel.status === 'idle'
                    && kernel.connectionStatus === 'connected';
            }""")
            if not ready:
                raise RuntimeError('The browser kernel is not connected and idle')
            print(f'Guest Python ready in {time.monotonic() - start:.1f} seconds')
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('public', type=Path)
    parser.add_argument('--config', type=Path, help='Check this staged Caddyfile without modifying it')
    parser.add_argument('--live', action='store_true', help='Launch the guest Notebook at ksu.codes')
    args = parser.parse_args()
    if not (args.config or args.live):
        parser.error('Choose --config before switching or --live afterwards')
    registry, lab, version = checked_notebook(args.public)
    if args.config:
        check_config(args.config.read_text(), registry)
        print('Notebook runtime present in both policy matchers')
    if args.live:
        check_browser(lab, version)
    print('Checked viewer', version)


if __name__ == '__main__':
    main()
