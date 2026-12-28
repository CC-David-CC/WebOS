import io
import unittest
import warnings
from zipfile import ZipFile, ZIP_DEFLATED
from webos_compute.notecraft_pages import list_pages, selected_pages


def pack(entries):
    data = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', UserWarning)
        with ZipFile(data, 'w', ZIP_DEFLATED) as archive:
            for name, content in entries:
                archive.writestr(name, content)
    return data.getvalue()


class NoteCraftPages(unittest.TestCase):
    def setUp(self):
        self.shared = 'NoteCraft/Project/Section/Shared/index.md'
        self.private = 'NoteCraft/Project/Section/Private/index.md'
        self.html = 'NoteCraft/Project/Section/Html/index.html'
        self.data = pack([(self.shared, '---\ntitle: Shared\n---\nPublic code JUNIPER-42'),
                          (self.private, 'private code NEVER-INDEX'),
                          (self.html, '<html><head><title>secret</title></head><body><p>Visible</p><script>hidden</script></body></html>'),
                          ('NoteCraft/Project/Section/.notecraft/versions/old/index.md', 'old text')])

    def test_list_excludes_hidden_pages(self):
        self.assertEqual(list_pages(self.data), sorted([self.shared, self.private, self.html]))

    def test_only_explicit_selection_is_read(self):
        pages = selected_pages(self.data, [self.shared, self.html])
        self.assertEqual(pages[0]['text'], 'Public code JUNIPER-42')
        self.assertIn('Visible', pages[1]['text'])
        self.assertNotIn('hidden', pages[1]['text'])
        self.assertNotIn('secret', pages[1]['text'])
        self.assertNotIn('NEVER-INDEX', str(pages))

    def test_missing_duplicate_and_unsafe_paths_fail_closed(self):
        for selection in ([], [self.shared, self.shared], ['NoteCraft/../private/index.md'],
                          ['NoteCraft/Project/Section/.hidden/index.md'], ['NoteCraft/Project/missing/index.md']):
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                selected_pages(self.data, selection)
        with self.assertRaises(ValueError):
            selected_pages(pack([(self.shared, 'one'), (self.shared, 'two')]), [self.shared])

    def test_changed_archive_is_read_fresh(self):
        changed = pack([(self.shared, 'updated')])
        self.assertEqual(selected_pages(changed, [self.shared])[0]['text'], 'updated')
        with self.assertRaises(ValueError):
            selected_pages(changed, [self.private])

    def test_page_limit_matches_retrieval(self):
        pages = [f'NoteCraft/Project/Section/Page{i}/index.md' for i in range(13)]
        data = pack([(name, f'Page {i}') for i, name in enumerate(pages)])
        self.assertEqual(len(selected_pages(data, pages[:12])), 12)
        with self.assertRaises(ValueError):
            selected_pages(data, pages)

    def test_oversized_page_is_rejected(self):
        data = pack([(self.shared, 'a' * (256 * 1024 + 1))])
        with self.assertRaises(ValueError):
            selected_pages(data, [self.shared])


if __name__ == '__main__':
    unittest.main()
