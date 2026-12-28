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


@unittest.skipUnless(os.getenv('TEST_CHAT_FILES_SERVICE'), 'requires isolated chat PostgreSQL schema')
class NoteCraftDocumentAccessTest(unittest.TestCase):
    def test_selected_notes_follow_source_and_revocation(self):
        import io
        from unittest.mock import patch
        from zipfile import ZIP_DEFLATED, ZipFile
        from webos_compute.retrieval import Changed, Retrieval, chat_sources

        def archive(shared, private='NEVER-INDEX'):
            buf = io.BytesIO()
            with ZipFile(buf, 'w', ZIP_DEFLATED) as z:
                z.writestr('NoteCraft/Atlas/Plans/Shared/index.md', shared)
                z.writestr('NoteCraft/Atlas/Plans/Private/index.md', private)
            return buf.getvalue()

        shared = 'NoteCraft/Atlas/Plans/Shared/index.md'
        private = 'NoteCraft/Atlas/Plans/Private/index.md'
        uid = lambda: str(uuid.uuid4())
        owner, thread = uid(), uid()
        principal = SimpleNamespace(sub=owner, kind='registered')
        files = Files()
        files.data = archive('Launch code JUNIPER-42')
        access = DocumentAccess(os.environ['TEST_CHAT_FILES_SERVICE'], lambda _: principal)
        access.store = files
        actor = {'scope': owner+'/'+thread, 'subject': owner, 'turn': uid()}
        path = 'Documents/Atlas.notecraft'
        def dispatch(operation, **kwargs):
            return access.dispatch(principal, {'thread': thread, 'operation': operation, **kwargs}, files)

        listed = dispatch('list-chat-note-pages', path=path)
        self.assertEqual(listed['pages'], sorted([shared, private]))
        with self.assertRaises(ValueError):
            dispatch('share-chat-file', path=path, expectedDigest='0'*64, notePages=[shared])
        with self.assertRaises(ValueError):
            dispatch('share-chat-file', path=path, expectedDigest=listed['digest'])
        dispatch('share-chat-file', path=path, expectedDigest=listed['digest'], notePages=[shared])
        row, = access.context(actor)
        self.assertIn('JUNIPER-42', row['excerpt'])
        self.assertNotIn('NEVER-INDEX', row['excerpt'])
        with self.assertRaises(ValueError):
            dispatch('change-chat-access', fileId=files.identity, mode='edit')
        with patch.dict(os.environ, {'WEBOS_OV_TENANT':'lab', 'WEBOS_OV_SECRET':'s'*32, 'WEBOS_OV_KEY':'k'*32}):
            retrieval = Retrieval(os.environ['TEST_CHAT_FILES_SERVICE'])
            sources = chat_sources([row])
            # Exercise the actual ranking and database lifecycle with an
            # in-memory stand-in for the private OpenViking HTTP service.
            indexed = {}
            def fake_worker(uid, route, body=None):
                if route == 'content/batch-write':
                    for op in body['operations']:
                        indexed[op['uri']] = op['content']
                    return {'vector_status':'complete'}
                if route == 'search/find':
                    return {'resources':[{'uri':uri, 'level':2} for uri in indexed
                                         if any(uri.startswith(root+'/') for root in body['target_uri'])]}
                return {}
            retrieval.call = fake_worker
            hits = retrieval.rank(owner, 'ai-chat', thread, sources, 'launch code', lambda: sources)
            self.assertIn('JUNIPER-42', hits[0]['text'])
            self.assertNotIn('NEVER-INDEX', str(indexed))
            self.assertEqual(len(sources),1)
            self.assertIn(shared.rsplit('/index.md',1)[0], sources[0].name)
            uid_, _, versions = retrieval.snapshot(owner, 'ai-chat', thread, sources)
            old_version = next(iter(versions))
            old_uri = f'viking://user/{uid_}/resources/{old_version}/l1-0.md'
            old_label = retrieval.opaque('cite', old_uri)[:24]
            self.assertIn('JUNIPER-42', retrieval.resolve(owner, 'ai-chat', thread, sources, old_label)['text'])
            files.data = archive('Updated code CEDAR-73')
            files.ordinal += 1
            latest = chat_sources(access.context(actor))
            with self.assertRaises(Changed):
                retrieval.rank(owner, 'ai-chat', thread, sources, 'launch code', lambda: latest)
            latest_hits = retrieval.rank(owner, 'ai-chat', thread, latest, 'updated code', lambda: latest)
            self.assertIn('CEDAR-73', latest_hits[0]['text'])
            self.assertIn('CEDAR-73', latest[0].text)
            self.assertNotIn('NEVER-INDEX', latest[0].text)
            with self.assertRaises(Changed):
                retrieval.resolve(owner, 'ai-chat', thread, latest, old_label)
            _, _, latest_versions = retrieval.snapshot(owner, 'ai-chat', thread, latest)
            self.assertNotIn(old_version, latest_versions)
            current_digest = files.file_version()['sha256']
            dispatch('share-chat-file', path=path, expectedDigest=current_digest, notePages=[shared, private])
            two = chat_sources(access.context(actor))
            self.assertEqual(len(two), 2)
            self.assertNotEqual(two[0].file_id, two[1].file_id)
            self.assertIn('NEVER-INDEX', two[1].text)
            dispatch('share-chat-file', path=path, expectedDigest=current_digest, notePages=[shared])
            selected = chat_sources(access.context(actor))
            self.assertEqual(len(selected),1)
            self.assertNotIn('NEVER-INDEX', selected[0].text)
            self.assertNotEqual(two[0].grant, selected[0].grant)
            with self.assertRaises(Changed):
                retrieval.resolve(owner, 'ai-chat', thread, selected, old_label)
            # Removing the selected page makes the current source unavailable.
            buf = io.BytesIO()
            with ZipFile(buf, 'w', ZIP_DEFLATED) as z:
                z.writestr(private, 'private')
            files.data = buf.getvalue()
            files.ordinal += 1
            with self.assertRaisesRegex(ValueError, 'selected NoteCraft page'):
                access.context(actor)
            dispatch('change-chat-access', fileId=files.identity, mode='remove')
            self.assertEqual(chat_sources(access.context(actor)), [])
            with self.assertRaises(Changed):
                retrieval.resolve(owner, 'ai-chat', thread, [], old_label)
        principal.sub = uid()
        self.assertEqual(dispatch('list-chat-files')['files'], [])


@unittest.skipUnless(os.getenv('TEST_REAL_OPENVIKING') == '1' and os.getenv('TEST_CHAT_FILES_SERVICE'),
                     'requires isolated real OpenViking and chat PostgreSQL')
class NoteCraftOpenVikingIntegrationTest(unittest.TestCase):
    def test_real_index_change_and_revoke(self):
        import io
        from zipfile import ZipFile
        from webos_compute.retrieval import Changed, Retrieval, chat_sources

        page = 'NoteCraft/Atlas/Plans/Shared/index.md'
        private = 'NoteCraft/Atlas/Plans/Private/index.md'
        def archive(text):
            data = io.BytesIO()
            with ZipFile(data, 'w') as z:
                z.writestr(page, text)
                z.writestr(private, 'The private code is NEVER-INDEX-9041.')
            return data.getvalue()
        uid = lambda: str(uuid.uuid4())
        owner, thread = uid(), uid()
        principal = SimpleNamespace(sub=owner, kind='registered')
        files = Files()
        files.data = archive('The launch code is JUNIPER-4281.')
        access = DocumentAccess(os.environ['TEST_CHAT_FILES_SERVICE'], lambda _:principal)
        access.store = files
        actor = {'scope':owner+'/'+thread, 'subject':owner, 'turn':uid()}
        path = 'Documents/Atlas.notecraft'
        def dispatch(operation, **kw):
            return access.dispatch(principal, {'thread':thread, 'operation':operation, **kw}, files)
        listed = dispatch('list-chat-note-pages', path=path)
        dispatch('share-chat-file', path=path, expectedDigest=listed['digest'], notePages=[page])
        retrieval = Retrieval(os.environ['TEST_CHAT_FILES_SERVICE'])
        def sources():
            return chat_sources(access.context(actor))
        first = sources()
        hits = retrieval.rank(owner, 'ai-chat', thread, first, 'What is the launch code?', sources)
        self.assertEqual(len(hits), 1)
        self.assertIn('JUNIPER-4281', hits[0]['text'])
        self.assertNotIn('NEVER-INDEX-9041', str(hits))
        private_query = retrieval.rank(owner, 'ai-chat', thread, first, 'What is the private code?', sources)
        self.assertNotIn('NEVER-INDEX-9041', str(private_query))
        old_label = hits[0]['label']
        self.assertIn('JUNIPER-4281', retrieval.resolve(owner, 'ai-chat', thread, sources(), old_label)['text'])
        original_call = retrieval.call
        def change_while_searching(user, route, body=None):
            answer = original_call(user, route, body)
            if route == 'search/find':
                files.data = archive('The launch code is CEDAR-7319.')
                files.ordinal += 1
            return answer
        retrieval.call = change_while_searching
        with self.assertRaises(Changed):
            retrieval.rank(owner, 'ai-chat', thread, first, 'What is the launch code?', sources)
        retrieval.call = original_call
        with self.assertRaises(Changed):
            retrieval.resolve(owner, 'ai-chat', thread, sources(), old_label)
        latest = sources()
        changed = retrieval.rank(owner, 'ai-chat', thread, latest, 'What is the launch code?', sources)
        self.assertEqual(len(changed), 1)
        self.assertIn('CEDAR-7319', changed[0]['text'])
        self.assertNotIn('NEVER-INDEX-9041', str(changed))
        def revoke_while_searching(user, route, body=None):
            answer = original_call(user, route, body)
            if route == 'search/find':
                dispatch('change-chat-access', fileId=files.identity, mode='remove')
            return answer
        retrieval.call = revoke_while_searching
        with self.assertRaises(Changed):
            retrieval.rank(owner, 'ai-chat', thread, latest, 'What is the code?', sources)
        retrieval.call = original_call
        self.assertEqual(sources(), [])
        with self.assertRaises(Changed):
            retrieval.resolve(owner, 'ai-chat', thread, sources(), changed[0]['label'])
        self.assertEqual(retrieval.rank(owner, 'ai-chat', thread, [], 'launch code', sources), [])
        retrieval.cleanup(limit=32)
