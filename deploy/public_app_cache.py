"""Check a viewer against its predecessor, then emit only public Caddy header rules."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

APP = 'assets/desktop/apps/'
REGISTRY = 'assets/desktop/apps.json'
MANIFEST = 'assets/desktop/cache-manifest.json'
PROFILE = 'viewer-profile.json'
LONG = 'private, max-age=31536000, immutable, must-revalidate'
CHECK = 'private, no-cache, must-revalidate'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


def inventory(doc):
    rows = {row['path']: row for row in doc['files']}
    require(len(rows) == len(doc['files']), 'Repeated public file')
    return rows


def checked(root, rel, rows):
    p = root / rel
    require(not p.is_symlink() and p.resolve().is_relative_to(root.resolve()), 'Outside viewer')
    row = rows[rel]
    require(p.stat().st_size == row['bytes'] and digest(p) == row['sha256'], 'Changed asset '+rel)
    return p


def bundle_checks(apps):
    # Two existing Node builders order files using English collation. Python
    # assemblers use sorted JSON. Accept only the exact digest of an inventory.
    script = """
    const hash = b=>require('node:crypto').createHash('sha256').update(b).digest('hex');
    const apps = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
    console.log(JSON.stringify(apps.filter(({files,bundleSHA256})=>{
      const entries = Object.entries(files);
      for (const values of [entries,entries.slice().sort(([a],[b])=>a.localeCompare(b,'en'))]) {
        for (const first of [true,false]) {
          const doc = Object.fromEntries(values.map(([k,{bytes,sha256}])=>
            [k,first?{bytes,sha256}:{sha256,bytes}]));
          if (hash(JSON.stringify(doc))===bundleSHA256) return true;
        }
      }
      return false;
    }).map(a=>a.id)));
    """
    valid = set(json.loads(subprocess.check_output(
        ['node','-e',script], input=json.dumps(apps).encode(), timeout=60)))
    for app in apps:
        if sha(json.dumps(app['files'], sort_keys=True).encode()) == app['bundleSHA256']:
            valid.add(app['id'])
    return valid


def app_paths(apps, previews, rows, previous, valid):
    """Deny changed content at an old URL even when the old bundle is no longer active."""
    immutable, revalidate = [], []
    folders = {}
    for name, row in rows.items():
        if name.startswith(APP):
            fields = name.split('/', 5)
            if len(fields) == 6:
                folders.setdefault((fields[3], fields[4]), {})[fields[5]] = row
    for app in apps:
        key, bundle = app['id'], app['bundleSHA256']
        require(re.fullmatch(r'[a-z0-9][a-z0-9_-]*', key) and
                re.fullmatch(r'[0-9a-f]{64}', bundle), 'Invalid bundle identifier')
        prefix = APP + key + '/' + bundle + '/'
        require(app['path'] == prefix+'index.mjs', 'Wrong edition path for '+key)
        require(set(folders.get((key, bundle), {})) == set(app['files']), 'Incomplete bundle '+key)
        for name, meta in app['files'].items():
            require(name and not set(name.split('/')).intersection({'', '.', '..'}) and '\\' not in name,
                    'Invalid path for '+key)
            path = prefix+name
            require(rows[path] == dict(meta, path=path), 'Registry mismatch '+path)
            require(previous.get(path, rows[path]) == rows[path], 'Reused URL with new bytes '+path)
        if key in previews:
            continue
        # Legacy bundles without a reproducible inventory hash must revalidate.
        (immutable if key in valid else revalidate).append('/'+prefix+'*')
    return immutable, revalidate


def rules(immutable, revalidate):
    lines = ['\theader >Cache-Control "no-store"']
    for name, paths, policy in [('webosPublicEdition',immutable,LONG), ('webosRecheck',revalidate,CHECK)]:
        if not paths:
            continue
        lines += ['\t@'+name+' {', '\t\tmethod GET HEAD',
                  '\t\tpath '+' '.join(sorted(paths)), '\t\tnot header Authorization *', '\t}',
                  '\theader @'+name+' {','\t\tCache-Control "'+policy+'"',
                  '\t\tmatch status 200 304','\t}']
    return '\n'.join(lines)+'\n'


def generate(root, previous_root, parent, overlay=None):
    old = json.loads((previous_root/'viewer-release.json').read_bytes())
    previous = inventory(old)
    def locate(rel):
        if overlay is not None and (overlay/rel).is_file():
            return overlay
        return root
    def read(rel):
        return checked(locate(rel), rel, rows).read_bytes()
    release = json.loads((locate('viewer-release.json')/'viewer-release.json').read_bytes())
    rows = inventory(release)
    profile = json.loads(read(PROFILE))
    apps = json.loads(read(REGISTRY))['apps']
    require(profile.get('offlineCache') is False, 'Offline worker must remain disabled')
    previews = set(profile['accountCanaries'])
    require(previews == set(json.loads(checked(previous_root,PROFILE,previous).read_bytes())['accountCanaries']),
            'Review preview permissions separately')
    require(len({a['id'] for a in apps}) == len(apps) and previews <= {a['id'] for a in apps},
            'Incomplete application registry')
    manifest = json.loads(read(MANIFEST))
    require(re.fullmatch(r'[0-9a-f]{40}',parent) and manifest.get('release') == parent,
            'The edition must include the exact parent commit')
    require(manifest['id'] == sha(read('bootstrap.js')+read(PROFILE)+read(REGISTRY)),
            'Rebuild the edition manifest from the final viewer bytes')
    immutable, revalidate = app_paths(apps,previews,rows,previous,bundle_checks(apps))
    # Dedicated public qcodex pieces carry the SHA-256 of the compressed body.
    # Its unversioned browser driver must check back with the server.
    disks = set()
    for path, row in rows.items():
        part = re.fullmatch(r'assets/qcodex/([a-f0-9]{64})/parts/([a-f0-9]{64})', path)
        if part:
            require(row['sha256'] == part[2] and previous.get(path,row) == row, 'Invalid qcodex piece')
            disks.add(part[1])
        if path.startswith(APP) or part:
            if previous.get(path) != row:
                checked(locate(path),path,rows)
    for disk in sorted(disks):
        prefix = 'assets/qcodex/'+disk+'/'
        require(rows[prefix+'linux.erofs']['sha256'] == disk,'Wrong qcodex disk')
        parts = json.loads(read(prefix+'parts.json'))
        require(parts['disk'] == disk and parts['bytes'] == rows[prefix+'linux.erofs']['bytes'],
                'Wrong piece inventory')
        require(all(rows[prefix+'parts/'+h]['bytes'] == size for h,size,_ in parts['parts']),
                'Missing public disk piece')
        immutable.append('/'+prefix+'parts/*')
        revalidate.append('/'+prefix+'dist/*')
    # Some engines use stable file names across releases. Store those bodies
    # privately but always ask the origin before reusing one.
    engines = {p.split('/')[0] for p in rows if re.fullmatch(r'[a-z0-9-]+craft/[^/]+\.wasm',p)}
    revalidate += ['/'+name+'/*' for name in sorted(engines)]
    print(f'{len(immutable)-len(disks)} verified bundle directories, {len(disks)} disk sets, '
          f'{len(revalidate)} revalidation paths, {len(previews)} protected previews', file=sys.stderr)
    return rules(immutable,revalidate)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('viewer',type=Path)
    parser.add_argument('--previous',type=Path,required=True)
    parser.add_argument('--parent',required=True)
    parser.add_argument('--overlay',type=Path)
    args = parser.parse_args()
    print(generate(args.viewer,args.previous,args.parent,args.overlay),end='')
