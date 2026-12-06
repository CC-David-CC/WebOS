"""A revision receipt authorizes updates only to files created by this chat."""
import base64
from dataclasses import dataclass, field
import hashlib
import hmac
import json
import os
import re
import time
import uuid
import secrets
import threading

from .wordcraft import native_save, save_tool
from .wordcraft_reference import MAX_FILE, edit, extract

RECEIPT = re.compile(r'^\[wordcraft-revision\]: urn:webos:wordcraft:([A-Za-z0-9_-]{1,1024})\.([a-f0-9]{64})$', re.M)
OFFER = re.compile(r'^\[webos-edit-selection\]: urn:webos:selection:([A-Za-z0-9_-]{43})$', re.M)
SELECTED = re.compile(r'^\[webos-file-edit\]: urn:webos:edit:([A-Za-z0-9_-]{1,8192})\.([a-f0-9]{64})$', re.M)
NAME = re.compile(r"[\w][\w .()-]{0,90}\.docx", re.UNICODE)


@dataclass
class PendingSave:
    subject: str
    session: str
    path: str
    previous: str | None
    data: bytes | None
    change: tuple[str, str] | None = None
    actor: dict | None = None
    file_receipt: dict | None = None
    retry_after: float = 0
    finished: threading.Event = field(default_factory=threading.Event)
    writing: bool = False
    error: Exception | None = None


class WordCraftTurns:
    def __init__(self, key, executable):
        self.access = None
        self.key = key
        self.executable = executable
        self.lock = threading.Lock()
        self.pending = {}
        self.selections = {}

    def signature(self, scope, encoded):
        return hmac.digest(self.key, ('wordcraft\n' + scope + '\n' + encoded).encode(), 'sha256').hex()

    def prepare(self, scope, messages):
        documents = {}
        clean = []
        for message in messages:
            content = message['content']
            if message['role'] == 'assistant':
                for encoded, signature in RECEIPT.findall(content):
                    if hmac.compare_digest(signature, self.signature(scope, encoded)):
                        name, digest = json.loads(base64.urlsafe_b64decode(encoded + '==='))
                        documents[name] = digest
                content = RECEIPT.sub('', content).strip()
            clean.append({**message, 'content': content})
        guidance = ('For normal questions, respond directly. When the user asks to create or revise a '
                    'WordCraft document, use save_wordcraft_document and supply its complete content. '
                    'Use the existing file for follow-ups. Do not declare a save yourself. '
                    'Files available in this chat: ' + json.dumps(list(documents)))
        return documents, [{'role': 'system', 'content': guidance}, *clean], save_tool(list(documents))

    @staticmethod
    def read_file(store, principal, path):
        fd, _, digest = store.open_read_snapshot(principal, path, maximum_bytes=MAX_FILE)
        with os.fdopen(fd, 'rb') as stream:
            return stream.read(MAX_FILE + 1), digest

    def select(self, principal, request, store):
        if (principal.kind != 'registered' or set(request) != {'resource','operation','path','mode','thread'}
                or request['mode'] not in ('reference','edit')):
            raise ValueError('Choose a file and its access mode.')
        thread = request['thread']
        if thread != 'new':
            thread = str(uuid.UUID(thread))
        path = request['path']
        data, digest = self.read_file(store, principal, path)
        text = extract(path, data)
        result = {'path': path, 'text': text, 'sha256': digest}
        if request['mode'] == 'edit':
            with self.lock:
                now = time.monotonic()
                self.selections = {k:v for k,v in self.selections.items() if v['until'] > now}
                if len(self.selections) >= 1024:
                    raise ValueError('Too many pending selections.')
                token = secrets.token_urlsafe(32)
                self.selections[token] = dict(owner=principal.sub, sid=principal.sid, thread=thread,
                                              path=path, digest=digest, until=now+3600)
                result['selection'] = token
        return result

    def selections_for(self, actor, messages):
        edits = {}
        scope = actor['scope']
        for m in messages:
            if m['role'] == 'user':
                with self.lock:
                    for token in OFFER.findall(m['content']):
                        value = self.selections.get(token)
                        if not value or value['until'] < time.monotonic() or (value['owner'],value['sid']) != (actor['subject'],actor['sid']):
                            continue
                        thread = scope.rsplit('/',1)[1]
                        if value['thread'] in ('new',thread):
                            value['thread'] = thread
                            edits[value['path']] = value['digest']
            elif m['role'] == 'assistant':
                for encoded, sig in SELECTED.findall(m['content']):
                    if hmac.compare_digest(sig,self.signature('selected/'+scope,encoded)):
                        path,digest = json.loads(base64.urlsafe_b64decode(encoded+'==='))
                        edits[path] = digest
        return edits

    def selection_receipts(self, scope, edits):
        result=[]
        for path,digest in edits.items():
            encoded=base64.urlsafe_b64encode(json.dumps([path,digest]).encode()).decode().rstrip('=')
            sig=self.signature('selected/'+scope,encoded)
            result.append(f'[webos-file-edit]: urn:webos:edit:{encoded}.{sig}')
        return ''.join('\n\n'+item for item in result)

    def revise(self, actor, edits, args):
        path = args.get('path')
        before,after = args.get('before'),args.get('after')
        if not isinstance(path,str) or path not in edits or not isinstance(before,str) or not isinstance(after,str):
            raise ValueError('Choose an editable file and a specific passage.')
        work=PendingSave(actor['subject'],actor['sid'],path,edits[path],None,(before,after))
        work.actor = actor
        self.await_save(work)
        if not self.access:
            edits[path]=hashlib.sha256(work.data).hexdigest()
        if self.access and path.lower().endswith('.docx'):
            return self.report_reply(actor,path,False) + f'\n\nChanged “{before}” to “{after}”.'
        return f'Saved **{path}** in WebOS Files.\n\nChanged “{before}” to “{after}”.'

    def save(self, actor, documents, arguments):
        target = arguments.get('target')
        if target == 'new':
            title = arguments.get('title')
            if not isinstance(title, str) or not title.strip():
                raise ValueError('WordCraft needs a document title.')
            stem = re.sub(r'[^\w .()-]+', ' ', title.removesuffix('.docx')).strip(' .')[:80]
            name = (stem or 'Document') + '.docx'
            previous = None
        elif isinstance(target, str) and target in documents:
            name, previous = target, documents[target]
        else:
            raise ValueError('Choose a file created in this chat.')
        if not NAME.fullmatch(name):
            raise ValueError('Invalid document name.')
        paragraphs = arguments.get('paragraphs')
        data = native_save(paragraphs, self.executable)
        pending = PendingSave(actor['subject'], actor['sid'], 'Documents/' + name, previous, data)
        pending.actor = actor
        self.await_save(pending)
        digest = hashlib.sha256(data).hexdigest()
        encoded = base64.urlsafe_b64encode(json.dumps([name, digest]).encode()).decode().rstrip('=')
        sig = self.signature(actor['scope'], encoded)
        preview = '\n\n'.join(item['text'] for item in paragraphs)
        if self.access:
            return self.report_reply(actor,pending.path,previous is None) + '\n\n' + preview
        return f'Saved **{pending.path}** in WebOS Files.\n\n{preview}\n\n[wordcraft-revision]: urn:webos:wordcraft:{encoded}.{sig}'

    @staticmethod
    def report_reply(actor,path,created):
        title = re.sub(r'([\\*_[\]<>`])', r'\\\1', path.split('/')[-1][:-5])
        status = 'Saved to My Files' if created else 'Changes saved'
        return f'**{title}** · {status}\n\n[Open in WordCraft](/ai-chat/webos-report/{actor["turn"]})'

    def await_save(self, pending):
        ticket = secrets.token_urlsafe(32)
        with self.lock:
            self.pending[ticket] = pending
        try:
            if not pending.finished.wait(60):
                with self.lock:
                    if not pending.writing:
                        self.pending.pop(ticket, None)
                        raise ValueError('Reopen AI Chat to authorize saving the document.')
                # A signed Files operation already owns the write. Await its actual outcome.
                while not pending.finished.wait(1):
                    with self.lock:
                        if not pending.writing:
                            self.pending.pop(ticket,None)
                            raise ValueError('The save timed out. Check My Files for the latest version.')
            if pending.error:
                raise pending.error
        finally:
            with self.lock:
                self.pending.pop(ticket, None)

    def ticket_for(self, grant):
        with self.lock:
            return next((k for k, p in self.pending.items() if not p.writing and time.monotonic() >= p.retry_after and
                         (p.subject, p.session) == (grant.subject, grant.sid)), None)

    def commit(self, principal, ticket, store):
        with self.lock:
            work = self.pending.get(ticket)
            if not work or (principal.sub, principal.sid, principal.kind) != (work.subject, work.session, 'registered'):
                return {'accepted': False}
            if work.writing:
                return {'accepted': False}
            work.writing = True
        try:
            if work.change and not self.access:
                data, digest = self.read_file(store, principal, work.path)
                if digest != work.previous:
                    raise ValueError('The file changed. Select its current revision before editing.')
                work.data = edit(work.path, data, *work.change)
            saved = (self.access.commit(work.actor, work, store, principal) if self.access else
                     store.put(principal, work.path, work.data, previous_sha256=work.previous))
            if not self.access and saved.get('sha256') != hashlib.sha256(work.data).hexdigest():
                raise ConnectionError('The file save is unconfirmed.')
        except Exception as exc:
            if self.access and self.access.can_retry(exc):
                with self.lock:
                    work.retry_after = time.monotonic() + 3
                    work.writing = False
                return {'accepted':False,'retryable':True}
            work.error = exc
            raise
        finally:
            if work.writing:
                work.finished.set()
        return {'accepted': True, 'path': work.path, 'sha256': saved['sha256']}
