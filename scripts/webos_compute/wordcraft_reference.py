"""Extract selected text and apply exact edits without rebuilding unrelated DOCX parts."""
from io import BytesIO
from pathlib import PurePosixPath
from xml.parsers import expat
from xml.sax.saxutils import escape
from zipfile import ZipFile

from .wordcraft import WORD

MAX_FILE = 4 * 1024 * 1024
MAX_TEXT = 50000


def _document_xml(package):
    members = package.infolist()
    if (len(members) > 2048 or sum(m.file_size for m in members) > 32 * 1024 * 1024
            or len({m.filename for m in members}) != len(members)
            or any(m.flag_bits & 1 for m in members)):
        raise ValueError('Choose a smaller, unencrypted Word document.')
    return package.read('word/document.xml')


def _paragraphs(xml):
    parser = expat.ParserCreate(namespace_separator='|')
    paragraphs = []
    stack = []
    span = None

    def reject(*_):
        raise ValueError('Unsupported document XML.')

    def start(name, _attrs):
        nonlocal span
        if name == WORD + '|p':
            stack.append([])
            paragraphs.append(stack[-1])
        elif name == WORD + '|t' and stack:
            offset = xml.index(b'>', parser.CurrentByteIndex) + 1
            span = [offset, offset, '']
            stack[-1].append(span)
        elif name in (WORD + '|br', WORD + '|tab') and stack:
            stack[-1].append([None, None, '\n' if name.endswith('|br') else '\t'])

    def end(name):
        nonlocal span
        if name == WORD + '|p':
            stack.pop()
        if name == WORD + '|t' and span is not None:
            span[1] = max(span[0], parser.CurrentByteIndex)
            span = None

    def chars(text):
        if span is not None:
            span[2] += text

    parser.StartDoctypeDeclHandler = reject
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    parser.Parse(xml, True)
    return paragraphs


def extract(path, data):
    if len(data) > MAX_FILE:
        raise ValueError('Choose a file under 4 MiB.')
    ext = PurePosixPath(path).suffix.lower()
    if ext == '.docx':
        with ZipFile(BytesIO(data)) as z:
            paragraphs = _paragraphs(_document_xml(z))
        text = '\n'.join(''.join(span[2] for span in p) for p in paragraphs)
    elif ext in ('.txt', '.md'):
        text = data.decode('utf-8-sig')
    else:
        raise ValueError('Choose a DOCX, Markdown or plain text file.')
    if not text.strip() or len(text) > MAX_TEXT:
        raise ValueError('Choose a text document with at most 50,000 characters.')
    return text


def edit(path, data, before, after):
    if not all(isinstance(s, str) for s in (before, after)) or not before or before == after or len(after) > MAX_TEXT:
        raise ValueError('An edit needs a specific passage and replacement.')
    if extract(path, data).count(before) != 1:
        raise ValueError('Choose a passage that occurs exactly once.')
    if not path.lower().endswith('.docx'):
        return data.replace(before.encode(), after.encode(), 1)
    if any(c in after for c in ('\r','\n','\t')) or any(ord(c)<32 for c in after):
        raise ValueError('Revise one Word paragraph at a time.')
    output = BytesIO()
    with ZipFile(BytesIO(data)) as src:
        xml = _document_xml(src)
        if any(m.filename.startswith('_xmlsignatures/') for m in src.infolist()):
            raise ValueError('This document has a digital signature.')
        matches = []
        for p in _paragraphs(xml):
            content = ''.join(span[2] for span in p)
            start = content.find(before)
            if start < 0:
                continue
            finish = start + len(before)
            pos = 0
            for lo, hi, text in p:
                nxt = pos + len(text)
                if pos < finish and start < nxt and text:
                    if lo is None:
                        raise ValueError('Choose a passage within one line.')
                    replacement = text[:max(0, start-pos)] + (after if pos<=start else '') + text[max(0,finish-pos):]
                    matches.append((lo,hi,escape(replacement).encode()))
                pos = nxt
        if not matches:
            raise ValueError('Choose a passage inside one paragraph.')
        for lo,hi,replacement in reversed(matches):
            xml = xml[:lo] + replacement + xml[hi:]
        with ZipFile(output, 'w') as dst:
            for m in src.infolist():
                dst.writestr(m,xml if m.filename=='word/document.xml' else src.read(m))
    result=output.getvalue()
    if extract(path,result) != extract(path,data).replace(before,after,1):
        raise ValueError('WordCraft could not confirm the requested edit.')
    return result
