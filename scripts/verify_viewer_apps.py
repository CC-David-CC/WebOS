"""Check the launcher inventory of a built or hosted WebOS release."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


def unique_ids(values, origin):
    if not isinstance(values, list) or not all(isinstance(v, str) and v.strip() for v in values):
        raise ValueError(f'Invalid IDs in {origin}')
    if len(set(values)) != len(values):
        raise ValueError(f'Duplicate IDs in {origin}')
    return set(values)


def check_apps(release, build, profile, registry, catalog=None):
    """The profile lists launchers. A shared bundle can serve two launchers."""
    ids = unique_ids(profile['apps'], 'profile')
    for doc, label in ((build, 'build'), (release, 'release')):
        actual = unique_ids(doc['apps'], label)
        if actual != ids:
            raise ValueError(f'{label} missing {sorted(ids - actual)}, extra {sorted(actual - ids)}')
        if doc['apps'] != profile['apps']:
            raise ValueError(f'Different launcher order in {label}')
    packages = unique_ids([item['id'] for item in registry['apps']], 'registry')
    expected = ids.copy()
    views = {'kiri-moto', 'mesh-tool'}
    if ids & views:
        if not views <= ids or 'grid-tools' in ids:
            raise ValueError('Expected both Grid Tools launchers')
        expected = (ids - views) | {'grid-tools'}
    tools = profile.get('backgroundTools', [])
    if any(doc.get('backgroundTools', []) != tools for doc in (build, release)):
        raise ValueError('Inconsistent background tools')
    if tools != (['ffmpeg'] if 'motion-studio' in ids else []) or 'ffmpeg' in ids:
        raise ValueError('Unexpected background tools')
    expected.update(tools)
    if packages != expected:
        raise ValueError(f'Registry missing {sorted(expected - packages)}, extra {sorted(packages - expected)}')
    if catalog is not None:
        if unique_ids([item['id'] for item in catalog['apps']], 'catalog') != ids:
            raise ValueError('Catalog differs from the launcher set')
        for item in catalog['apps']:
            if not item['path'] or not all(isinstance(s, str) and s.strip() for s in item['path']):
                raise ValueError('Missing menu path')
            if item['id'] == 'jsketcher' and item.get('source') != 'apps/acad':
                raise ValueError('The jsketcher launcher is assembled from apps/acad')
            if type(item['guest']) is not bool:
                raise ValueError('Missing guest observation')
    return {'launchers': len(ids), 'bundles': len(packages)}


def verify_site(site, catalog=None):
    release = json.loads((site / 'viewer-release.json').read_bytes())

    def read(name):
        row, = (r for r in release['files'] if r['path'] == name)
        data = (site / name).read_bytes()
        if row['bytes'] != len(data) or row['sha256'] != sha256(data).hexdigest():
            raise ValueError(f'Inventory digest or size mismatch for {name}')
        return json.loads(data)

    return check_apps(release, read('viewer-build.json'), read('viewer-profile.json'),
                      read('assets/desktop/apps.json'), catalog)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path)
    parser.add_argument('--catalog', type=Path)
    args = parser.parse_args()
    snapshot = json.loads(args.catalog.read_bytes()) if args.catalog else None
    print(json.dumps(verify_site(args.site, snapshot)))
