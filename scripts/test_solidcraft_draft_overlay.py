"""Focused checks for the paired browser and device build, entirely offline."""
import json
from pathlib import Path
import tempfile
import unittest

from package_craft_engine import digest, encode
from solidcraft_draft_overlay import BRIDGE, browser_entry, marker_source, merge_desktop


class MarkerCatalogTests(unittest.TestCase):
    def setUp(self):
        def app(name, body):
            entry = dict(bytes=len(body), sha256=digest(body))
            files = {'index.mjs': entry}
            bundle = digest(encode(files))
            return dict(id=name, files=files, kind='browser', bundleSHA256=bundle,
                        path=f'assets/desktop/apps/{name}/{bundle}/index.mjs', **entry)
        self.before = {'apps': [app('other', b'a'), app('solidcraft', b'b')]}
        self.after = {'apps': [app('other', b'c'), app('solidcraft', b'b')]}
        self.old = encode(self.before)
        self.marker = dict(id=digest(b'jsprofile' + self.old), release='last',
                           version='webos-viewer-cache-disabled/1')
        self.step = dict(parentCommit='last', deviceCatalogSHA256=digest(self.old))

    def check(self, **overrides):
        args = dict(bootstrap=b'js', profile=b'profile', active=encode(self.after), marker=self.marker,
                    previous_step=self.step, earlier=self.old)
        return marker_source(**{**args, **overrides})

    def test_current_marker_needs_no_override(self):
        self.assertIsNone(self.check(active=self.old, earlier=None))
        with self.assertRaises(ValueError):
            self.check(earlier=None)

    def test_accept_prior_disabled_marker_without_replacing_the_active_catalog(self):
        record = self.check()
        self.assertEqual(record, dict(catalogSHA256=digest(self.old), markerId=self.marker['id'],
                         retainedBundles={'other': self.after['apps'][0]['bundleSHA256']}))

    def test_unrelated_or_enabled_markers(self):
        for overrides in [
            dict(earlier=self.old + b' '), dict(profile=b'elsewhere'), dict(bootstrap=b'wrong'),
            dict(active=self.old), dict(marker=dict(self.marker, version='enabled')),
            dict(marker=dict(self.marker, release='another')), dict(marker=dict(self.marker, id='other')),
            dict(previous_step=dict(self.step, deviceCatalogSHA256=digest(b'bad'))),
        ]:
            with self.subTest(case=overrides), self.assertRaises(ValueError):
                self.check(**overrides)

    def test_reject_catalog_replacement(self):
        active = self.after['apps']
        for change in [
            {'apps': list(reversed(active))}, {'apps': active[:1]}, dict(self.after, new=True),
            {'apps': [dict(active[0], path='redirect'), active[1]]},
            {'apps': [dict(active[0], bundleSHA256='bad'), active[1]]},
            {'apps': [dict(active[0], kind='other'), active[1]]},
            {'apps': [active[0], dict(active[1], bytes=9)]},
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check(active=encode(change))


class DeviceTests(unittest.TestCase):
    def setUp(self):
        self.viewer = b''.join(b'line %d\n' % i for i in range(42))
        self.device = self.viewer.replace(b'line 4\n', b'keep device registration\n')
        self.proposed = self.viewer.replace(b'line 25\n', b'inserted\nline 25\n')

    def test_preserve_device_edits(self):
        result = merge_desktop(self.viewer, self.proposed, self.device)
        self.assertEqual(result, self.proposed.replace(b'line 4\n', b'keep device registration\n'))

    def test_reject_overlapping_edits(self):
        with self.assertRaises(ValueError):
            merge_desktop(self.viewer, self.proposed, self.viewer.replace(b'line 25\n', b'conflict\n'))

    def test_reject_ambiguous_context(self):
        with self.assertRaises(ValueError):
            merge_desktop(self.viewer, self.proposed, self.device + self.viewer)


class BundleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.sources = self.folder / 'components'
        self.old = self.folder / 'previous'
        self.new = self.folder / 'proposed'
        self.old.mkdir()
        self.new.mkdir()
        self.entry = {'files': {}}
        self.inputs = {name: digest(b'before') for name in BRIDGE}
        self.inputs['apps/qcodex/index.mjs'] = digest(b'unrelated')
        self.old.joinpath('sources.json').write_text(json.dumps(self.inputs))
        self.updated = dict(self.inputs)
        for name in BRIDGE:
            path = self.sources / name.removeprefix('apps/')
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(name.encode())
            self.updated[name] = digest(path.read_bytes())
        for name in ('index.css', 'index.mjs'):
            data = name.encode()
            self.entry['files'][name] = {'sha256': digest(data)}
            (self.old / name).write_bytes(data)
            (self.new / name).write_bytes(data if name == 'index.css' else b'next')

    def check_entry(self):
        (self.new / 'sources.json').write_text(json.dumps(self.updated))
        return browser_entry(self.folder, self.sources, self.inputs, self.entry)

    def test_exact_bridge(self):
        changed, script = self.check_entry()
        self.assertEqual(set(changed), set(BRIDGE))
        self.assertEqual(script, b'next')

    def test_reject_different_base(self):
        (self.old / 'index.mjs').write_bytes(b'newer deployed entry')
        with self.assertRaises(ValueError):
            self.check_entry()

    def test_reject_different_source(self):
        self.updated[BRIDGE[0]] = digest(b'different')
        with self.assertRaises(ValueError):
            self.check_entry()

    def test_reject_missing_source(self):
        del self.updated[BRIDGE[1]]
        with self.assertRaises(ValueError):
            self.check_entry()

    def test_reject_extra_change(self):
        self.updated['apps/qcodex/index.mjs'] = digest(b'unexpected change')
        with self.assertRaises(ValueError):
            self.check_entry()

    def test_reject_style_change(self):
        (self.new / 'index.css').write_bytes(b'different style')
        with self.assertRaises(ValueError):
            self.check_entry()


if __name__ == '__main__':
    unittest.main()
