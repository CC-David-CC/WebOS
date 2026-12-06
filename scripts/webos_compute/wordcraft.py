"""Build editable Word documents from the WordCraft chat tool's paragraph model."""
from io import BytesIO
import re
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

WORD = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
DOC_REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
TYPES = 'http://schemas.openxmlformats.org/package/2006/content-types'
SPACE = '{http://www.w3.org/XML/1998/namespace}space'
FORMATS = ('title', 'heading', 'paragraph')
ET.register_namespace('w', WORD)


def word(parent, tag, **attrs):
    return ET.SubElement(parent, f'{{{WORD}}}{tag}',
                         {f'{{{WORD}}}{name}': value for name, value in attrs.items()})


def document_bytes(paragraphs):
    if not isinstance(paragraphs, list) or not 1 <= len(paragraphs) <= 250:
        raise ValueError('A WordCraft document needs 1–250 paragraphs.')
    document = ET.Element(f'{{{WORD}}}document')
    body = word(document, 'body')
    total = 0
    for item in paragraphs:
        if not isinstance(item, dict) or set(item) != {'kind', 'text'} or item['kind'] not in FORMATS:
            raise ValueError('Use title, heading or paragraph for each block.')
        value = item['text']
        if not isinstance(value, str) or not value.strip() or re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]', value):
            raise ValueError('Use printable text in each paragraph.')
        total += len(value)
        if total > 50000:
            raise ValueError('The WordCraft draft exceeds 50,000 characters.')
        paragraph = word(body, 'p')
        run = word(paragraph, 'r')
        if item['kind'] != 'paragraph':
            props = word(run, 'rPr')
            word(props, 'b')
            word(props, 'sz', val='36' if item['kind'] == 'title' else '28')
        for token in re.split(r'(\n|\t)', value.replace('\r\n', '\n').replace('\r', '\n')):
            if token in ('\n', '\t'):
                word(run, 'br' if token == '\n' else 'tab')
            elif token:
                node = word(run, 't')
                node.set(SPACE, 'preserve')
                node.text = token

    section = word(body, 'sectPr')
    word(section, 'pgSz', w='12240', h='15840')
    word(section, 'pgMar', top='1440', right='1440', bottom='1440', left='1440',
         header='720', footer='720', gutter='0')
    types = ET.Element('Types', xmlns=TYPES)
    ET.SubElement(types, 'Default', Extension='rels', ContentType='application/vnd.openxmlformats-package.relationships+xml')
    ET.SubElement(types, 'Override', PartName='/word/document.xml',
                  ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml')
    rels = ET.Element('Relationships', xmlns=REL)
    ET.SubElement(rels, 'Relationship', Id='rId1', Type=DOC_REL+'/officeDocument', Target='word/document.xml')
    buf = BytesIO()
    with ZipFile(buf, 'w') as package:
        for name, root in [('[Content_Types].xml', types), ('_rels/.rels', rels), ('word/document.xml', document)]:
            # A replay of a saved turn must produce the same Files digest.
            entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            package.writestr(entry, ET.tostring(root, encoding='utf-8', xml_declaration=True),
                             compress_type=ZIP_DEFLATED)
    return buf.getvalue()


def save_tool(document_names):
    """Only server-bound names from the current account and conversation can be revised."""
    target = {'type': 'string', 'enum': ['new', *document_names],
              'description': 'Use new only to create a separate document. For revisions choose the existing file.'}
    block = {'type': 'object', 'properties': {
        'kind': {'type': 'string', 'enum': list(FORMATS)}, 'text': {'type': 'string'}},
        'required': ['kind', 'text'], 'additionalProperties': False}
    return {'type': 'function', 'function': {
        'name': 'save_wordcraft_document',
        'description': 'Create or revise one editable WordCraft document. Include the complete revised document. Preserve all other sections.',
        'parameters': {'type': 'object', 'properties': {
            'target': target,
            'title': {'type': 'string', 'description': 'A short filename title for a new document.'},
            'paragraphs': {'type': 'array', 'items': block}},
            'required': ['target', 'title', 'paragraphs'], 'additionalProperties': False}}}


def native_save(paragraphs, executable):
    """Have the pinned WordCraft engine open and save the draft inside a per-turn directory."""
    import json
    import subprocess
    from pathlib import Path
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(prefix='webos-wordcraft-') as folder:
        source = Path(folder) / 'draft.docx'
        saved = Path(folder) / 'saved.docx'
        source.write_bytes(document_bytes(paragraphs))
        commands = [
            ('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {},
                            'clientInfo': {'name': 'WebOS AI Chat', 'version': '1'}}),
            ('notifications/initialized', {}),
            ('tools/call', {'name': 'open_document', 'arguments': {'path': str(source)}}),
            ('tools/call', {'name': 'save_document', 'arguments': {'path': str(saved)}}),
        ]
        requests = []
        for i, (method, params) in enumerate(commands):
            message = {'jsonrpc': '2.0', 'method': method, 'params': params}
            if method != 'notifications/initialized':
                message['id'] = i
            requests.append(json.dumps(message))
        proc = subprocess.run([executable, 'mcp', '--author', 'WebOS Qwen',
                               '--automation-read-root', folder, '--automation-write-root', folder],
                              input='\n'.join(requests) + '\n', text=True, capture_output=True,
                              timeout=60, check=True, cwd=folder)
        replies = {r['id']: r for line in proc.stdout.splitlines() if 'id' in (r := json.loads(line))}
        for i in (0, 2, 3):
            reply = replies.get(i, {}).get('result')
            if not isinstance(reply, dict) or reply.get('isError'):
                raise ValueError('WordCraft could not save this document.')
        if not saved.is_file() or not 0 < saved.stat().st_size <= 2 * 1024 * 1024:
            raise ValueError('WordCraft returned an invalid file.')
        return saved.read_bytes()
