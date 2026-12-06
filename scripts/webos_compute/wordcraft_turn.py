"""A revision receipt authorizes updates only to files created by this chat."""
import base64
from dataclasses import dataclass, field
import hashlib
import hmac
import json
import re
import secrets
import threading

from .wordcraft import native_save, save_tool

RECEIPT = re.compile(r'^\[wordcraft-revision\]: urn:webos:wordcraft:([A-Za-z0-9_-]{1,1024})\.([a-f0-9]{64})$', re.M)
NAME = re.compile(r"[\w][\w .()-]{0,90}\.docx", re.UNICODE)


@dataclass
class PendingSave:
    subject: str
    session: str
    path: str
    previous: str | None
    data: bytes
    finished: threading.Event = field(default_factory=threading.Event)
    writing: bool = False
    error: Exception | None = None


class WordCraftTurns:
    def __init__(self, key, executable):
        self.key = key
        self.executable = executable
        self.lock = threading.Lock()
        self.pending = {}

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
                pending.finished.wait()
            if pending.error:
                raise pending.error
        finally:
            with self.lock:
                self.pending.pop(ticket, None)
        digest = hashlib.sha256(data).hexdigest()
        encoded = base64.urlsafe_b64encode(json.dumps([name, digest]).encode()).decode().rstrip('=')
        sig = self.signature(actor['scope'], encoded)
        preview = '\n\n'.join(item['text'] for item in paragraphs)
        return f'Saved **{pending.path}** in WebOS Files.\n\n{preview}\n\n[wordcraft-revision]: urn:webos:wordcraft:{encoded}.{sig}'

    def ticket_for(self, grant):
        with self.lock:
            return next((k for k, p in self.pending.items() if not p.writing and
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
            saved = store.put(principal, work.path, work.data, previous_sha256=work.previous)
            if saved.get('sha256') != hashlib.sha256(work.data).hexdigest():
                raise ConnectionError('The file save is unconfirmed.')
        except Exception as exc:
            work.error = exc
            raise
        finally:
            work.finished.set()
        return {'accepted': True, 'path': work.path, 'sha256': saved['sha256']}
