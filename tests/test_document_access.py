import hashlib
import os
from contextlib import contextmanager
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from webos_compute.document_access import DocumentAccess
from webos_compute.wordcraft import document_bytes
from webos_compute.wordcraft_turn import PendingSave


class Files:
    def __init__(self):
        self.identity = str(uuid.uuid4())
        self.ordinal = 0
        self.data = None

    def file_version(self, *args, **kwargs):
        return {'sha256': hashlib.sha256(self.data).hexdigest(),
                'acceptedRevision': f'{self.identity}.{self.ordinal}'}

    def read(self, *args, **kwargs):
        return dict(self.file_version(), bytes=self.data)

    def put(self, principal, path, data, previous_sha256=None, previous_revision=None):
        if self.data is not None:
            version = self.file_version()
            if (previous_sha256, previous_revision) != (version['sha256'],version['acceptedRevision']):
                raise ValueError('File changed.')
        self.data = data
        self.ordinal += 1
        return self.file_version()


@unittest.skipUnless(os.getenv('TEST_CHAT_FILES_SERVICE'), 'requires isolated chat PostgreSQL schema')
class DocumentAccessTest(unittest.TestCase):
    def test_create_revise_reopen_revoke(self):
        uid = lambda: str(uuid.uuid4())
        owner,thread = uid(),uid()
        principal = SimpleNamespace(sub=owner, kind='registered')
        files = Files()
        access = DocumentAccess(os.environ['TEST_CHAT_FILES_SERVICE'], lambda _:principal)
        access.store = files
        actor = {'scope':owner+'/'+thread,'subject':owner,'turn':uid()}
        path = 'Documents/Pond.docx'
        def dispatch(operation, **kwargs):
            return access.dispatch(principal,dict(operation=operation,thread=thread,**kwargs),files)
        pending = PendingSave(owner,'session',path,None,document_bytes([{'kind':'paragraph','text':'Beavers build dams.'}]))
        transaction = access.transaction
        @contextmanager
        def interrupted(owner, thread):
            with transaction(owner,thread) as db:
                yield db
                raise ConnectionError('Simulated loss before the chat database commit.')
        access.transaction = interrupted
        with self.assertRaises(ConnectionError):
            access.commit(actor,pending,files,principal)
        access.transaction = transaction
        access.commit(actor,pending,files,principal)
        self.assertEqual(files.ordinal,1)
        first = actor['turn']
        def edit_turn():
            row, = access.context(actor)
            actor['revisions'] = {path:(row['revision'],str(row['permission_id']))}
            actor['turn'] = uid()
            return PendingSave(owner,'session',path,row['digest'],None,('dams','ponds'))
        access.commit(actor,edit_turn(),files,principal)
        self.assertEqual(dispatch('open-chat-report',turn=first)['acceptedRevision'],files.identity+'.2')
        self.assertIn('ponds',access.context(actor)[0]['excerpt'])
        self.assertEqual(dispatch('pause-chat-files')['files'][0]['mode'], 'off')
        dispatch('change-chat-access',fileId=files.identity,mode='edit')
        stale = edit_turn()
        dispatch('change-chat-access',fileId=files.identity,mode='remove')
        self.assertEqual(dispatch('list-chat-files')['files'],[])
        with self.assertRaisesRegex(ValueError,'selected file changed'):
            dispatch('share-chat-file',path=path,expectedDigest='0'*64)
        dispatch('share-chat-file',path=path)
        dispatch('change-chat-access',fileId=files.identity,mode='edit')
        with self.assertRaisesRegex(ValueError,'permission changed'):
            access.commit(actor,stale,files,principal)
        self.assertEqual(files.ordinal,2)
        principal.sub = uid()
        self.assertEqual(dispatch('list-chat-files')['files'],[])
        with self.assertRaisesRegex(ValueError,'unavailable'):
            dispatch('open-chat-report',turn=first)
