"""Private launch exchange. Never expose the exchange secret to the app frame."""

import asyncio
import base64
import hashlib
import hmac
import secrets
import time
import uuid
from aiohttp import web
from ai_chat_sso import AIChat


class OpenWebUI(AIChat):
    def __init__(self, accounts, origin, key_file, store):
        super().__init__(accounts, origin, key_file)
        self.store = store

    def issue(self, principal, request):
        return dict(super().issue(principal, request), origin=self.origin)

    def credential(self, subject):
        # A stable service identity preserves gateway replay across logins.
        digest = hmac.digest(self.key, b'open-webui/' + subject.encode(), 'sha256')
        key_id = uuid.UUID(bytes=digest[:16], version=4)
        secret = base64.urlsafe_b64encode(hmac.digest(self.key, digest, 'sha256')).decode().rstrip('=')
        token = f'ccapi_{key_id.hex}_{secret}'
        with self.store.transaction() as db:
            self.store.lock_account(db, subject)
            db.execute(
                """INSERT INTO api_key (id,owner,label,verifier)
                VALUES (%s,%s,'Open WebUI',%s) ON CONFLICT(id) DO NOTHING""",
                (key_id, subject, hashlib.sha256(token.encode()).digest()),
            )
        if self.store.authenticate(token)['owner'] != subject:
            raise web.HTTPForbidden()
        return token

    async def exchange(self, request):
        if not hmac.compare_digest(request.headers.get('Authorization', ''), 'Bearer ' + self.key.hex()):
            raise web.HTTPForbidden()
        data = await request.json()
        if (
            not isinstance(data, dict)
            or set(data) not in ({'ticket'}, {'session'})
            or not all(isinstance(x, str) and len(x) == 43 for x in data.values())
        ):
            raise web.HTTPBadRequest()
        ticket = data.get('ticket')
        sid = data.get('session')
        with self.lock:
            grant = self.tickets.pop(ticket, None) if ticket else self.sessions.get(sid)
        if not grant or grant.expires <= time.monotonic() or not await asyncio.to_thread(self.active, grant):
            raise web.HTTPUnauthorized()
        result = {'subject': grant.subject, 'name': grant.name}
        if ticket:
            from dataclasses import replace

            sid = secrets.token_urlsafe(32)
            result.update(session=sid, key=await asyncio.to_thread(self.credential, grant.subject))
            with self.lock:
                self.sessions = {k: v for k, v in self.sessions.items() if v.expires > time.monotonic()}
                self.sessions[sid] = replace(grant, expires=time.monotonic() + 86400)
        return web.json_response(result, headers={'Cache-Control': 'no-store'})

    async def context(self, request):
        """Only the authenticated WebUI backend supplies its checked attachment snapshots."""
        if not self.retrieval or not hmac.compare_digest(
                request.headers.get('Authorization',''), 'Bearer ' + self.key.hex()):
            raise web.HTTPForbidden()
        if not request.content_length or request.content_length > 1024 * 1024:
            raise web.HTTPBadRequest()
        from webos_compute.retrieval import Source, Unavailable, answer_labels, evidence_prompt
        data = await request.json()
        with self.lock:
            grant = self.sessions.get(data.get('session'))
        if not grant or grant.expires <= time.monotonic() or not await asyncio.to_thread(self.active, grant):
            raise web.HTTPUnauthorized()
        try:
            thread = str(uuid.UUID(data['thread']))
            sources = [Source(**item) for item in data['files']]
            for source in sources:
                uuid.UUID(source.file_id)
                if not source.grant or not source.revision or len(source.text) > 50000:
                    raise ValueError
            scope = grant.subject, 'open-webui', thread
            options = await asyncio.to_thread(self.assistant.options, *scope)
            if 'label' in data:
                reply = self.retrieval.resolve(*scope, sources, data['label'])
            else:
                question = data['question']
                preferences = await asyncio.to_thread(self.assistant.context, grant.subject, question
                                                     ) if options['preferences'] else ''
                reply = dict(preferences=preferences, evidence='', links=[], notice='')
                if sources:
                    import re
                    hits = []
                    if options['search'] and not re.search(r'\b(summary|summarize|summarise|entire|whole)\b', question, re.I):
                        try:
                            # WebUI reopens the chat and files after this call, before prompt composition.
                            hits = await asyncio.to_thread(self.retrieval.rank, *scope, sources, question, lambda: sources)
                        except Unavailable:
                            reply['notice'] = 'Search unavailable. Used the full shared text.'
                    if hits:
                        if 'citation_key' in data:
                            reply['citation_labels'] = answer_labels(hits, data['citation_key'])
                        reply['evidence'] = evidence_prompt(hits, reply.get('citation_labels'))
                        reply['links'] = [dict(label=h['label'], line=h['line']) for h in hits]
                    else:
                        if sum(len(s.text.encode()) for s in sources) > 24000:
                            raise web.HTTPRequestEntityTooLarge(max_size=24000, actual_size=sum(len(s.text.encode()) for s in sources))
                        reply['evidence'] = evidence_prompt([dict(name=s.name, text=s.text) for s in sources])
            if not await asyncio.to_thread(self.active, grant):
                raise web.HTTPUnauthorized()
            return web.json_response(reply, headers={'Cache-Control':'no-store'})
        except (ValueError, KeyError, TypeError):
            raise web.HTTPConflict(text='File access changed. Check your attachments.') from None
