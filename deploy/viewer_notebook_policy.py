"""Register a published JupyterLite runtime with the viewer's existing Caddy policy."""
import argparse
import json
from pathlib import Path
import re


def with_notebook_runtime(config, registry):
    notebook, = (app for app in registry['apps'] if app['id'] == 'notebook')
    digest = notebook['bundleSHA256']
    directory = f'/assets/desktop/apps/notebook/{digest}/'
    if (not re.fullmatch('[0-9a-f]{64}', digest)
            or '/' + notebook['path'] != directory + 'index.mjs'
            or 'node_modules/jupyterlite/lab/index.html' not in notebook['files']):
        raise ValueError('Invalid Notebook runtime entry in the viewer registry')

    runtime = directory + 'node_modules/jupyterlite/*'
    lines = config.splitlines(keepends=True)
    runtime_path = re.compile(r'/assets/desktop/apps/notebook/[0-9a-f]{64}/node_modules/jupyterlite/\*')
    matches = []
    for selector in (['@other_viewer', 'not', 'path'], ['@notebookRuntime', 'path']):
        indexes = [i for i, line in enumerate(lines) if line.split()[:len(selector)] == selector]
        if len(indexes) != 1:
            raise ValueError('Expected one existing ' + selector[0] + ' matcher')
        i = indexes[0]
        paths = {token for token in lines[i].split()[len(selector):] if runtime_path.fullmatch(token)}
        if not paths:
            raise ValueError('JupyterLite policy has no pinned runtime')
        matches.append((i, paths))
    if matches[0][1] != matches[1][1]:
        raise ValueError('Notebook policy and default exclusion cover different runtimes')
    if runtime not in matches[0][1]:
        for i, _ in matches:
            line = lines[i].rstrip('\r\n')
            lines[i] = line + ' ' + runtime + lines[i][len(line):]
    return ''.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('caddyfile', type=Path)
    parser.add_argument('registry', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    updated = with_notebook_runtime(args.caddyfile.read_text(), json.loads(args.registry.read_bytes()))
    with args.output.open('x') as output:
        output.write(updated)
