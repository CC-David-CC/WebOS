"""Conversation file grants and confirmed WordCraft results on the chat database."""
from contextlib import contextmanager
import hashlib
import json
import uuid

from .wordcraft_reference import MAX_FILE, edit, extract


class DocumentAccess:
    def __init__(self, service, principal_for):
        self.principal_for = principal_for
        self.store = None
        self.service = service
        self.retrieval = self.assistant = None

    @staticmethod
    def can_retry(error):
        import psycopg
        return isinstance(error,(psycopg.OperationalError,TimeoutError,ConnectionError))

    @contextmanager
    def transaction(self, owner, thread):
        import psycopg
        with psycopg.connect(service=self.service, connect_timeout=4, client_encoding='UTF8') as db:
            # Serialize permission changes and the final write for this conversation.
            db.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))', (owner+'/'+thread,))
            yield db

    def rows(self, db, owner, thread):
        from psycopg.rows import dict_row
        with db.cursor(row_factory=dict_row) as cur:
            cur.execute('SELECT * FROM webos_chat_files.file_grant WHERE owner=%s AND thread=%s ORDER BY path',
                        (owner,thread))
            return cur.fetchall()

    def dispatch(self, principal, request, store):
        if principal.kind != 'registered':
            raise ValueError('Sign in to use your files.')
        raw = request.get('thread')
        if not isinstance(raw,str):
            raise ValueError('Choose a conversation.')
        thread = 'draft/'+str(uuid.UUID(raw[6:])) if raw.startswith('draft/') else str(uuid.UUID(raw))
        owner = principal.sub
        action = request['operation']
        if action == 'list-chat-note-pages':
            from .notecraft_pages import list_pages
            path = request.get('path')
            if not isinstance(path, str) or not path.lower().endswith('.notecraft'):
                raise ValueError('Choose a NoteCraft notebook in Files.')
            snapshot = store.read(principal, path, maximum_bytes=MAX_FILE)
            return {'pages': list_pages(snapshot['bytes']), 'digest': snapshot['sha256']}
        if action == 'open-chat-source' and self.retrieval:
            from .retrieval import chat_sources
            label = request.get('label')
            if not isinstance(label, str) or len(label) != 24 or not label.isascii():
                raise ValueError('Invalid citation.')
            rows = self.context({'subject':owner,'scope':owner+'/'+thread,'sid':principal.sid})
            return self.retrieval.resolve(owner, 'ai-chat', thread, chat_sources(rows), label)
        with self.transaction(owner,thread) as db:
            if action == 'pause-chat-files':
                db.execute('''UPDATE webos_chat_files.file_grant SET mode='off',permission_id=gen_random_uuid()
                              WHERE owner=%s AND thread=%s''', (owner,thread))
            elif action == 'share-chat-file':
                path = request.get('path')
                if not isinstance(path,str):
                    raise ValueError('Choose a file.')
                version = store.read(principal,path,maximum_bytes=MAX_FILE)
                if 'expectedDigest' in request and request['expectedDigest'] != version['sha256']:
                    raise ValueError('The selected file changed. Select it again.')
                revision = version['acceptedRevision']
                file_id = revision.split('.')[0]
                pages = request.get('notePages')
                if path.lower().endswith('.notecraft'):
                    from .notecraft_pages import selected_pages
                    if request.get('expectedDigest') != version['sha256']:
                        raise ValueError('The selected notebook changed. Select its pages again.')
                    selected_pages(version['bytes'], pages)
                else:
                    if pages is not None:
                        raise ValueError('Choose pages from a NoteCraft notebook.')
                    pages = []
                    extract(path,version['bytes'])
                db.execute("""INSERT INTO webos_chat_files.file_grant
                    (owner,thread,file_id,path,mode,revision,digest,note_pages) VALUES (%s,%s,%s,%s,'read',%s,%s,%s::jsonb)
                    ON CONFLICT(owner,thread,file_id) DO UPDATE SET path=excluded.path,
                    revision=excluded.revision,digest=excluded.digest,permission_id=gen_random_uuid(),
                    note_pages=excluded.note_pages,
                    mode=CASE WHEN jsonb_array_length(excluded.note_pages)>0 THEN 'read'
                              WHEN file_grant.mode='off' THEN 'read' ELSE file_grant.mode END""",
                    (owner,thread,file_id,path,revision,version['sha256'],json.dumps(pages)))
            elif action == 'change-chat-access':
                key = owner,thread,str(uuid.UUID(request['fileId']))
                mode = request['mode']
                if mode == 'remove':
                    db.execute('DELETE FROM webos_chat_files.file_grant WHERE owner=%s AND thread=%s AND file_id=%s',key)
                elif mode in ('off','read','edit'):
                    changed = db.execute("UPDATE webos_chat_files.file_grant SET mode=%s,permission_id=gen_random_uuid() WHERE owner=%s AND thread=%s AND file_id=%s AND (%s <> 'edit' OR jsonb_array_length(note_pages)=0)",
                               (mode,*key,mode))
                    if not changed.rowcount:
                        raise ValueError('This file was removed or does not support that permission.')
                else:
                    raise ValueError('Choose a file permission.')
            elif action == 'open-chat-report':
                row = db.execute('SELECT file_id,path FROM webos_chat_files.saved_reply WHERE owner=%s AND thread=%s AND turn=%s',
                                 (owner,thread,str(uuid.UUID(request['turn'])))).fetchone()
                if not row:
                    raise ValueError('This report is unavailable.')
                version = store.file_version(principal,row[1],maximum_bytes=MAX_FILE)
                if version['acceptedRevision'].split('.')[0] != str(row[0]):
                    raise ValueError('This file is no longer in My Files.')
                return dict(version,path=row[1])
            if self.retrieval and action in ('share-chat-file','change-chat-access','pause-chat-files'):
                self.retrieval.invalidate(db, owner, 'ai-chat', thread)
            return {'files':[{'fileId':str(r['file_id']),'path':r['path'],'mode':r['mode'],
                              'notePages':r.get('note_pages', [])}
                             for r in self.rows(db,owner,thread)]}

    def context(self, actor):
        owner, thread = actor['subject'], actor['scope'].rsplit('/',1)[1]
        with self.transaction(owner,thread) as db:
            if actor.get('draft'):
                draft = 'draft/'+str(uuid.UUID(actor['draft']))
                db.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))', (owner+'/'+draft,))
                db.execute('UPDATE webos_chat_files.file_grant SET thread=%s WHERE owner=%s AND thread=%s',
                           (thread,owner,draft))
            rows = self.rows(db,owner,thread)
        principal = self.principal_for(actor)
        for row in rows:
            if row['mode']=='off':
                continue
            snapshot = self.store.read(principal,row['path'],maximum_bytes=MAX_FILE)
            revision = snapshot['acceptedRevision']
            if revision.split('.')[0] != str(row['file_id']):
                raise ValueError('A shared file was replaced. Remove it and choose the new file.')
            if row.get('note_pages'):
                from .notecraft_pages import selected_pages
                row['selected_notes'] = selected_pages(snapshot['bytes'], row['note_pages'])
                row['excerpt'] = '\n\n'.join(page['text'] for page in row['selected_notes'])
            else:
                row['excerpt'] = extract(row['path'],snapshot['bytes'])
            row['digest'],row['revision'] = snapshot['sha256'],revision
        return rows

    def commit(self, actor, work, store, principal):
        owner, thread = actor['subject'], actor['scope'].rsplit('/',1)[1]
        with self.transaction(owner,thread) as db:
            prior = db.execute('SELECT path,file_id,revision FROM webos_chat_files.saved_reply WHERE owner=%s AND thread=%s AND turn=%s',
                               (owner,thread,actor['turn'])).fetchone()
            if prior:
                if prior[0] != work.path:
                    raise ValueError('This turn already saved a different file.')
                version = store.file_version(principal,work.path,maximum_bytes=MAX_FILE)
                if version['acceptedRevision'] != prior[2]:
                    raise ValueError('This turn was already saved. Open the latest version in My Files.')
                return version
            args = {'previous_sha256':work.previous}
            if work.previous is None and db.execute(
                    'SELECT 1 FROM webos_chat_files.file_grant WHERE owner=%s AND thread=%s AND path=%s',
                    (owner,thread,work.path)).fetchone():
                raise ValueError('A shared file already uses this name. Choose another name.')
            if work.previous:
                row = db.execute("""SELECT file_id,permission_id FROM webos_chat_files.file_grant
                    WHERE owner=%s AND thread=%s AND path=%s AND mode='edit'""",
                    (owner,thread,work.path)).fetchone()
                revision,permission = actor['revisions'].get(work.path,('',''))
                if not row or str(row[0]) != revision.split('.')[0] or str(row[1]) != permission:
                    raise ValueError('This file or its permission changed. Choose it again to edit.')
                args['previous_revision'] = revision
            if work.change and not work.file_receipt:
                snapshot = store.read(principal,work.path,maximum_bytes=MAX_FILE)
                if snapshot['acceptedRevision'] != args['previous_revision']:
                    raise ValueError('Your file changed. Choose its current version to edit.')
                work.data = edit(work.path,snapshot['bytes'],*work.change)
            extract(work.path,work.data)
            if work.file_receipt:
                saved = store.file_version(principal,work.path,maximum_bytes=MAX_FILE)
                if saved['acceptedRevision'] != work.file_receipt['acceptedRevision']:
                    raise ValueError('A newer version is already in My Files.')
            else:
                saved = store.put(principal,work.path,work.data,**args)
                work.file_receipt = saved
            if saved['sha256'] != hashlib.sha256(work.data).hexdigest():
                raise ConnectionError('The file save is unconfirmed.')
            rev = saved['acceptedRevision']
            key = owner,thread,rev.split('.')[0],work.path
            db.execute("""INSERT INTO webos_chat_files.file_grant
                (owner,thread,file_id,path,mode,revision,digest,created_here)
                VALUES (%s,%s,%s,%s,'edit',%s,%s,%s)
                ON CONFLICT(owner,thread,file_id) DO UPDATE SET revision=excluded.revision,
                digest=excluded.digest""", (*key,rev,saved['sha256'],work.previous is None))
            db.execute("""INSERT INTO webos_chat_files.saved_reply(owner,thread,file_id,path,revision,turn)
                VALUES (%s,%s,%s,%s,%s,%s)""", (*key,rev,actor['turn']))
            return saved
