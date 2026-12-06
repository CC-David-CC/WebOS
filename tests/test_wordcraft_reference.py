import hashlib
from io import BytesIO
import os
from pathlib import Path
import sys
from tempfile import TemporaryFile
from types import SimpleNamespace
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from webos_compute.wordcraft import document_bytes
from webos_compute.wordcraft_reference import edit, extract
from webos_compute.wordcraft_turn import WordCraftTurns


class ReferenceTest(unittest.TestCase):
    def test_edit_retains_other_parts_and_runs(self):
        original = document_bytes([{'kind':'paragraph','text':'Managed operations'},{'kind':'heading','text':'Education'}])
        buf=BytesIO()
        with ZipFile(BytesIO(original)) as src, ZipFile(buf,'w') as out:
            for m in src.infolist():
                data=src.read(m)
                if m.filename=='word/document.xml':
                    data=data.replace(b'Managed operations', b'Managed </w:t></w:r><w:r><w:rPr><w:b/></w:rPr><w:t>operations')
                out.writestr(m,data)
            out.writestr('word/media/test.bin',b'preserve')
        data=buf.getvalue()
        changed=edit('resume.docx',data,'Managed operations','Led operations')
        self.assertEqual(extract('resume.docx',changed),'Led operations\nEducation')
        with ZipFile(BytesIO(changed)) as z:
            self.assertEqual(z.read('word/media/test.bin'),b'preserve')
            self.assertIn(b'<w:b/>',z.read('word/document.xml'))

    def test_selected_authority_is_thread_and_owner_bound(self):
        turn=WordCraftTurns(b'k'*32,'/unused')
        principal=SimpleNamespace(sub='a',sid='s',kind='registered')
        raw=b'old text'
        def snapshot(*args,**kwargs):
            with TemporaryFile() as f:
                f.write(raw);f.seek(0)
                return os.dup(f.fileno()),len(raw),hashlib.sha256(raw).hexdigest()
        store=SimpleNamespace(open_read_snapshot=snapshot)
        req={'resource':'ai-chat','operation':'select-wordcraft-file','mode':'reference','path':'Documents/notes.txt','thread':'new'}
        self.assertNotIn('selection',turn.select(principal,req,store))
        req['mode']='edit'
        token=turn.select(principal,req,store)['selection']
        msgs=[{'role':'user','content':'[webos-edit-selection]: urn:webos:selection:'+token}]
        actor={'subject':'a','sid':'s','scope':'a/thread1'}
        requested=turn.selections_for(actor,msgs)
        self.assertIn(req['path'],requested)
        self.assertFalse(turn.selections_for(dict(actor,scope='a/thread2'),msgs))
        self.assertFalse(turn.selections_for(dict(actor,subject='b',scope='b/thread1'),msgs))
        saved=[{'role':'assistant','content':turn.selection_receipts(actor['scope'],requested)}]
        self.assertEqual(turn.selections_for(actor,saved),requested)
        self.assertFalse(turn.selections_for(dict(actor,scope='a/thread2'),saved))
