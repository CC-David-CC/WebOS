"""Test the on-disk viewer gate and the generated public path policy."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'deploy'))
import public_app_cache as cache


def encode(value):
    return json.dumps(value, separators=(',', ':')).encode()


def put(site, name, data):
    dest = site / name
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_bytes(data)


def assemble(root, parent='d'*40, public=b'compiled app'):
    apps = []
    for key, data in [('calculator', public), ('private-preview', b'preview')]:
        entry = {'bytes':len(data), 'sha256':cache.sha(data)}
        files = {'index.mjs':entry}
        digest = cache.sha(encode(files))
        path = cache.APP+key+'/'+digest+'/index.mjs'
        put(root,path,data)
        apps.append(dict(id=key,bundleSHA256=digest,files=files,path=path,**entry))
    put(root,'bootstrap.js',b'boot')
    p = encode(dict(accountCanaries=['private-preview'], offlineCache=False))
    r = encode(dict(apps=apps))
    put(root,cache.REGISTRY,r)
    put(root,cache.PROFILE,p)
    put(root,cache.MANIFEST,encode(dict(release=parent, id=cache.sha(b'boot'+p+r))))
    put(root,'wordcraft/e.wasm',b'engine')
    write_inventory(root)
    return apps[0]


def write_inventory(root):
    rows = []
    for f in root.rglob('*'):
        if f.is_file() and f.name != 'viewer-release.json':
            rows.append(dict(path=f.relative_to(root).as_posix(), bytes=f.stat().st_size,
                             sha256=cache.digest(f)))
    put(root,'viewer-release.json',encode(dict(files=rows)))


class PublicCache(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.old, self.site = self.root/'old', self.root/'site'
        self.prior = assemble(self.old, 'e'*40, b'prior')
        self.app = assemble(self.site)

    def test_public_edition_only(self):
        cfg = cache.generate(self.site, self.old, 'd'*40)
        self.assertIn(self.app['bundleSHA256'],cfg)
        self.assertNotIn(self.prior['bundleSHA256'],cfg)
        self.assertIn('method GET HEAD',cfg)
        self.assertIn('not header Authorization *',cfg)
        self.assertIn('match status 200 304',cfg)
        self.assertIn('no-store',cfg)
        self.assertIn('/wordcraft/*',cfg)
        self.assertIn(cache.CHECK,cfg)
        for key in ('private-preview','/gateway','/api/','/files/',cache.MANIFEST,cache.REGISTRY):
            self.assertNotIn(key,cfg)

    def test_parent_and_shell_must_match_the_edition(self):
        with self.assertRaisesRegex(ValueError,'parent'):
            cache.generate(self.site,self.old,'b'*40)
        put(self.site,'bootstrap.js',b'changed')
        write_inventory(self.site)
        with self.assertRaisesRegex(ValueError,'edition manifest'):
            cache.generate(self.site,self.old,'d'*40)

    def test_wrong_edition_path_or_file(self):
        put(self.site,self.app['path'],b'new app code')
        with self.assertRaisesRegex(ValueError,'Changed asset'):
            cache.generate(self.site,self.old,'d'*40)
        write_inventory(self.site)
        with self.assertRaisesRegex(ValueError,'Registry mismatch'):
            cache.generate(self.site,self.old,'d'*40)

    def test_reuse_and_partial_inventory_refused(self):
        rows = cache.inventory(json.loads((self.site/'viewer-release.json').read_bytes()))
        changed = deepcopy(rows)
        changed[self.app['path']]['sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError,'Reused URL'):
            cache.app_paths([self.app],set(),rows,changed,{'calculator'})
        rows[self.app['path']+'.extra'] = {}
        with self.assertRaisesRegex(ValueError,'Incomplete'):
            cache.app_paths([self.app],set(),rows,{},set())

    def test_unknown_packing_order_requires_revalidation(self):
        rows = cache.inventory(json.loads((self.site/'viewer-release.json').read_bytes()))
        immutable, revalidate = cache.app_paths([self.app],set(),rows,{},set())
        self.assertFalse(immutable)
        self.assertIn(self.app['bundleSHA256'],revalidate[0])

    def test_preview_changes_and_misnamed_pieces_refused(self):
        put(self.old,cache.PROFILE,b'{"accountCanaries":[]}')
        write_inventory(self.old)
        with self.assertRaisesRegex(ValueError,'preview'):
            cache.generate(self.site,self.old,'d'*40)
        assemble(self.old)
        put(self.site,'assets/qcodex/'+'a'*64+'/parts/'+'f'*64,b'wrong')
        write_inventory(self.site)
        with self.assertRaisesRegex(ValueError,'piece'):
            cache.generate(self.site,self.old,'d'*40)


if __name__ == '__main__':
    unittest.main()
