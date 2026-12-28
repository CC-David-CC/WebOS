"""Read only explicitly selected pages from a bounded NoteCraft archive."""
from html.parser import HTMLParser
from io import BytesIO
from pathlib import PurePosixPath
from zipfile import BadZipFile, ZipFile
import re
import stat

MAX_ARCHIVE = 4 * 1024 * 1024
MAX_PAGE = 256 * 1024
MAX_TEXT = 50000
MAX_ENTRIES = 8192
MAX_PAGES = 12


class _Visible(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ('head', 'script', 'style', 'template', 'svg'):
            self.hidden += 1
        elif not self.hidden and tag in ('p', 'div', 'br', 'li', 'tr', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag in ('head', 'script', 'style', 'template', 'svg') and self.hidden:
            self.hidden -= 1
        elif not self.hidden and tag in ('p', 'div', 'li', 'tr'):
            self.parts.append('\n')

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def _valid_page(name):
    if not isinstance(name, str) or len(name) > 2048 or '\\' in name or any(ord(c) < 32 for c in name):
        return False
    parts = name.split('/')
    return (len(parts) >= 3 and parts[0] == 'NoteCraft' and
            parts[-1] in ('index.md', 'index.html') and
            all(part not in ('', '.', '..') and not part.startswith('.') and len(part) <= 255 for part in parts))


def _entries(data):
    if not isinstance(data, bytes) or len(data) > MAX_ARCHIVE:
        raise ValueError('NoteCraft archive is too large.')
    try:
        archive = ZipFile(BytesIO(data))
        infos = archive.infolist()
    except (BadZipFile, OSError, ValueError) as exc:
        raise ValueError('Invalid NoteCraft archive.') from exc
    if len(infos) > MAX_ENTRIES:
        archive.close()
        raise ValueError('NoteCraft archive has too many entries.')
    seen = set()
    pages = {}
    for info in infos:
        name = info.filename
        if name in seen:
            archive.close()
            raise ValueError('NoteCraft archive has duplicate entries.')
        seen.add(name)
        if _valid_page(name):
            if (info.is_dir() or info.flag_bits & 1 or
                    stat.S_ISLNK(info.external_attr >> 16) or info.file_size > MAX_PAGE):
                archive.close()
                raise ValueError('NoteCraft page is unavailable or too large.')
            pages[name] = info
    return archive, pages


def list_pages(data):
    archive, pages = _entries(data)
    try:
        return sorted(pages)
    finally:
        archive.close()


def selected_pages(data, selected):
    if (not isinstance(selected, list) or not 1 <= len(selected) <= MAX_PAGES or
            any(not _valid_page(name) for name in selected) or len(set(selected)) != len(selected)):
        raise ValueError('Select between one and twelve distinct notebook pages.')
    archive, pages = _entries(data)
    try:
        result = []
        size = 0
        for name in selected:
            if name not in pages:
                raise ValueError('A selected NoteCraft page changed or is unavailable.')
            try:
                raw = archive.read(pages[name]).decode('utf-8', errors='strict')
            except (UnicodeError, BadZipFile, OSError, RuntimeError) as exc:
                raise ValueError('A selected NoteCraft page is unreadable.') from exc
            if name.endswith('.md'):
                raw = re.sub(r'\A---\s*\r?\n.*?\r?\n---\s*\r?\n', '', raw, count=1, flags=re.S)
                text = raw
            else:
                parser = _Visible()
                parser.feed(raw)
                parser.close()
                text = ''.join(parser.parts)
            size += len(text)
            if size > MAX_TEXT:
                raise ValueError('Selected NoteCraft pages are too large to share.')
            result.append({'page': name, 'name': str(PurePosixPath(name).parent), 'text': text})
        return result
    finally:
        archive.close()
