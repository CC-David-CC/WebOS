"""Same-origin JMAP relay authorized by the live, signed WebOS session."""
import asyncio
import base64
from dataclasses import dataclass, field
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import re
import secrets
import threading
import time
from urllib.parse import unquote, urlsplit

from aiohttp import ClientSession, ClientTimeout, ClientError, web
from yarl import URL
from webos_storage.policy import Denied

PREFIX = "/api/mailcraft/jmap"
TICKET = re.compile(r"Bearer ([A-Za-z0-9_-]{43})")
SUBJECT = re.compile(r"user:[0-9a-f-]{36}")
ADDRESS = re.compile(r"[a-z][a-z0-9]{2,27}@ksu\.codes")
MAX_UPLOAD = 64 * 1024 * 1024
MAX_JMAP = 4 * 1024 * 1024
MAX_MESSAGE_HEADERS = 256 * 1024
TTL = 90


@dataclass(frozen=True)
class Binding:
    address: str
    password: str = field(repr=False)
    login: str | None = None


@dataclass(frozen=True)
class Ticket:
    subject: str
    sid: str
    expires: float


async def mail_upload(stream):
    """Find the draft identity while relaying its original octets to JMAP."""
    from mail_billing import uploaded_message_identifier

    prefix = bytearray()
    identifier = None
    while len(prefix)<MAX_MESSAGE_HEADERS:
        part = await stream.read(65536)
        if not part:
            break
        prefix.extend(part)
        separator = re.search(rb'\r?\n\r?\n',prefix)
        if separator:
            identifier = uploaded_message_identifier(prefix[:separator.end()])
            break

    async def chunks():
        if prefix:
            yield bytes(prefix)
        async for part in stream.iter_chunked(65536):
            yield part

    return identifier,chunks()


def load_bindings(path):
    if Path(path).stat().st_size > 65536:
        raise ValueError("MailCraft account bindings are too large")
    rows = json.loads(Path(path).read_text())
    accounts = {}
    addresses = set()
    for subject, row in rows.items():
        address, password = row["address"], row["password"]
        if (not SUBJECT.fullmatch(subject) or not ADDRESS.fullmatch(address)
                or address in addresses or not 1 <= len(password) <= 256 or not password.isprintable()):
            raise ValueError("Invalid MailCraft account binding")
        accounts[subject] = Binding(address, password)
        addresses.add(address)
    return accounts


class MailGateway:
    def __init__(self, origin, binding_file, live, upstream="http://127.0.0.1:28881", *,
                 control=None, billing=None, meter_inbound=False):
        self.origin = origin
        self.host = urlsplit(origin).netloc
        self.bindings = load_bindings(binding_file)
        self.control = control
        self.billing = billing
        self.meter_inbound = meter_inbound
        self.upstream = upstream
        self.live = live
        self.tickets = {}
        self.lock = threading.Lock()
        self.http = None

    def issue(self, principal, request):
        operation = request.get("operation")
        if self.billing and operation in ("inbound-budget","inbound-settings","billing-workspaces"):
            if operation.startswith("inbound-") and not self.meter_inbound:
                raise Denied("Outside mail billing is unavailable.")
            expected = {"resource","operation"}
            payer = None
            if operation == "inbound-budget":
                expected.add("cap")
                if "sponsorship" in request:
                    expected.add("sponsorship")
                    payer = {"sponsorship":request["sponsorship"]}
            if (set(request) != expected or principal.kind != "registered"
                or principal.deadline <= time.time() or not self.live(principal.sub, principal.sid)):
                raise Denied("Sign in to access mail billing.")
            from mail_billing import BillingError
            try:
                if operation == "billing-workspaces":
                    return {"workspaces":self.billing.payers(principal)}
                if operation == "inbound-settings":
                    return self.billing.inbound_budget(principal)
                return {"cap": self.billing.set_budget(principal, request["cap"], payer)}
            except BillingError as error:
                kind = {403:web.HTTPForbidden,409:web.HTTPConflict,422:web.HTTPUnprocessableEntity}.get(error.status,web.HTTPServiceUnavailable)
                raise kind(text=str(error)) from None
        if request != {"resource": "mailcraft", "operation": "ticket"}:
            raise Denied("Unknown MailCraft operation.")
        now = time.time()
        if (principal.kind != "registered" or principal.deadline <= now
                or not self.live(principal.sub, principal.sid)):
            raise Denied("This account has no approved mailbox.")
        if self.control:
            try:
                ready = self.control.authorized_mailbox(principal.sub, create=True)
            except (KeyError, OSError, sqlite3.Error, ValueError):
                raise Denied("MailCraft is preparing your mailbox. Try again shortly.") from None
            if not ready:
                raise Denied("This account has no approved mailbox.")
        binding = self.find_binding(principal.sub)
        if not binding:
            raise Denied("This account has no approved mailbox.")
        token = secrets.token_urlsafe(32)
        with self.lock:
            self.tickets = {key: value for key, value in self.tickets.items() if value.expires > now}
            if len(self.tickets) >= 2048 or sum(t.subject == principal.sub for t in self.tickets.values()) >= 24:
                raise Denied("Too many MailCraft requests. Try again shortly.")
            self.tickets[sha256(token.encode()).digest()] = Ticket(
                principal.sub, principal.sid, min(now + TTL, principal.deadline),
            )
        result = {"address": binding.address, "session": self.origin + PREFIX + "/session", "ticket": token}
        if self.billing:
            result["billing"] = True
            result["inboundBudget"] = self.meter_inbound
        return result

    def find_binding(self, subject):
        if subject in self.bindings:
            return self.bindings[subject]
        if self.control and self.control.provision_key is not None:
            return Binding(*self.control.binding_details(subject))

    def authorize(self, authorization):
        match = TICKET.fullmatch(authorization)
        if not match:
            raise web.HTTPUnauthorized()
        with self.lock:
            ticket = self.tickets.get(sha256(match[1].encode()).digest())
        if ticket is None or ticket.expires <= time.time() or not self.live(ticket.subject, ticket.sid):
            raise web.HTTPUnauthorized()
        if self.control and not self.control.authorized_mailbox(ticket.subject):
            raise web.HTTPUnauthorized()
        binding = self.find_binding(ticket.subject)
        if binding is None:
            raise web.HTTPUnauthorized()
        return ticket, binding

    async def start(self, _app):
        self.http = ClientSession(timeout=ClientTimeout(total=45, connect=5), auto_decompress=False)

    async def stop(self, _app):
        if self.http:
            await self.http.close()

    def register(self, app):
        app.router.add_get(PREFIX + "/session", self.proxy, allow_head=False)
        app.router.add_get(PREFIX + "/download/{tail:.+}", self.proxy, allow_head=False)
        app.router.add_post(PREFIX, self.proxy)
        app.router.add_post(PREFIX + "/", self.proxy)
        app.router.add_post(PREFIX + "/upload/{tail:.+}", self.proxy)
        if self.billing is not None:
            app.router.add_post(PREFIX + "/delivery-quote", self.proxy)
            app.router.add_get(PREFIX + "/delivery/{reference}", self.proxy, allow_head=False)
        app.on_startup.append(self.start)
        app.on_cleanup.append(self.stop)

    def rewrite_session(self, result):
        for field in ("apiUrl", "downloadUrl", "uploadUrl", "eventSourceUrl"):
            address = result.get(field)
            if not address:
                continue
            parsed = urlsplit(address)
            if parsed.scheme != urlsplit(self.origin).scheme or parsed.netloc != self.host or (
                parsed.path != "/jmap" and not parsed.path.startswith("/jmap/")
            ):
                raise web.HTTPBadGateway()
            result[field] = self.origin + PREFIX + address.split("/jmap", 1)[1]
        return result

    async def proxy(self, request):
        if request.headers.getall("Host", []) != [self.host] or request.headers.getall("Origin", []) not in (
            [], [self.origin],
        ):
            raise web.HTTPForbidden()
        authorization = request.headers.getall("Authorization", [])
        if len(authorization) != 1:
            raise web.HTTPUnauthorized()
        ticket, binding = await asyncio.to_thread(self.authorize, authorization[0])
        raw_path, mark, query = request.raw_path.partition("?")
        if len(query) > 4096:
            raise web.HTTPBadRequest()
        if not raw_path.startswith(PREFIX):
            raise web.HTTPNotFound()
        tail = raw_path[len(PREFIX):]
        if any(part in (".", "..") or "\\" in part or "\0" in part
               for part in unquote(tail).split("/")):
            raise web.HTTPBadRequest()
        headers = {"Authorization": "Basic " + base64.b64encode(
            f"{binding.login or binding.address}:{binding.password}".encode()
        ).decode()}
        body = None
        imported = None
        upload_identifier = None
        if self.billing and (tail == "/delivery-quote" or tail.startswith("/delivery/") or
                             (request.method == "POST" and tail in ("", "/"))):
            from mail_billing import BillingError, parse_json, submission_batch
            try:
                if tail.startswith("/delivery/"):
                    statement = await asyncio.to_thread(self.billing.statement,ticket,request.match_info["reference"])
                    if statement is None:
                        raise web.HTTPNotFound()
                    return web.json_response(statement,headers={"Cache-Control":"no-store"})
                if request.content_length is None or request.content_length > MAX_JMAP:
                    raise BillingError("The mail request is too large.")
                raw = bytearray()
                async for part in request.content.iter_chunked(32768):
                    raw.extend(part)
                    if len(raw)>MAX_JMAP:
                        raise BillingError("The mail request is too large.")
                message = parse_json(raw)
                if tail == "/delivery-quote":
                    if message.keys() != {"request","business"} or not isinstance(message["request"],dict):
                        raise BillingError("Select the draft and who will pay for sending it.")
                    draft = submission_batch(message["request"])
                    if draft is None:
                        raise BillingError("Choose a draft with an explicit delivery envelope.")
                    quote = await asyncio.to_thread(self.billing.quote,ticket,binding,draft,message["business"])
                    return web.json_response(quote,headers={"Cache-Control":"no-store"})
                draft = submission_batch(message)
                if draft is not None:
                    return await self.billable_submit(request,headers,ticket,binding,draft)
                methods = message.get('methodCalls')
                if isinstance(methods,list) and any(isinstance(call,list) and len(call)==3 and
                                                     call[0]=='Email/import' for call in methods):
                    imported = message
                body = bytes(raw)
            except BillingError as error:
                return web.json_response({"error":str(error)},status=error.status,headers={"Cache-Control":"no-store"})
            except OSError:
                return web.json_response({"error":"Mail billing is temporarily unavailable."},status=503,
                                         headers={"Cache-Control":"no-store"})
        if request.method == "POST":
            size = request.content_length
            if size is None:
                raise web.HTTPLengthRequired()
            limit = MAX_UPLOAD if tail.startswith("/upload/") else MAX_JMAP
            if size > limit:
                raise web.HTTPRequestEntityTooLarge(max_size=limit, actual_size=size)
            headers["Content-Length"] = str(size)
            headers["Content-Type"] = request.headers.get("Content-Type", "application/octet-stream")
            if body is None:
                if self.billing and tail.startswith('/upload/') and request.content_type=='message/rfc822':
                    upload_identifier,body = await mail_upload(request.content)
                else:
                    body = request.content.iter_chunked(65536)
        target = URL(self.upstream + "/jmap" + tail + mark + query, encoded=True)
        try:
            async with self.http.request(request.method, target, headers=headers,
                                         data=body, allow_redirects=False) as upstream:
                outgoing = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
                if 300 <= upstream.status < 400:
                    raise web.HTTPBadGateway()
                if tail == "/session" and upstream.status == 200:
                    data = bytearray()
                    async for chunk in upstream.content.iter_chunked(65536):
                        data.extend(chunk)
                        if len(data) > 262144:
                            raise web.HTTPBadGateway()
                    parsed = self.rewrite_session(json.loads(data))
                    return web.json_response(parsed, headers=outgoing)
                if 200<=upstream.status<300 and (upload_identifier or imported):
                    from mail_billing import BillingError,parse_json
                    data = bytearray()
                    async for part in upstream.content.iter_chunked(65536):
                        data.extend(part)
                        if len(data)>MAX_JMAP:
                            raise web.HTTPBadGateway()
                    try:
                        result = parse_json(data)
                        if upload_identifier:
                            await asyncio.to_thread(self.billing.record_upload,ticket,binding,upload_identifier,result)
                        else:
                            await asyncio.to_thread(self.billing.record_imports,ticket,imported,result)
                    except BillingError as error:
                        return web.json_response({'error':str(error)},status=error.status,headers=outgoing)
                    return web.json_response(result,status=upstream.status,headers=outgoing)
                for field in ("Content-Type", "Content-Length", "Content-Disposition"):
                    if field in upstream.headers:
                        outgoing[field] = upstream.headers[field]
                result = web.StreamResponse(status=upstream.status, headers=outgoing)
                await result.prepare(request)
                async for chunk in upstream.content.iter_chunked(65536):
                    await result.write(chunk)
                return result
        except (ClientError, TimeoutError, json.JSONDecodeError):
            raise web.HTTPBadGateway(text="The mail service is temporarily unavailable.")

    async def billable_submit(self, request, headers, ticket, binding, draft):
        from mail_billing import BillingError, parse_json, wire

        confirmation = request.headers.getall("X-WebOS-Mail-Confirmation", [])
        if len(confirmation) != 1:
            raise BillingError("Review the delivery quote before sending.",409)
        batch,destinations = await asyncio.to_thread(self.billing.reserve,ticket,binding,draft,confirmation[0])
        if batch.get("submissionResponse"):
            return web.json_response(batch["submissionResponse"],headers={"Cache-Control":"no-store"})
        if not await asyncio.to_thread(self.billing.claim,batch["id"]):
            raise BillingError("This submission is already being checked. Open its delivery receipt before retrying.",409)

        envelope = draft.document["methodCalls"][-1][1]["create"][draft.creation]["envelope"]
        envelope["rcptTo"] = [{"email":item.address,"parameters":None} for item in destinations]
        headers["Content-Type"] = "application/json"
        try:
            async with self.http.post(self.upstream+"/jmap/",headers=headers,
                                      data=wire(draft.document),allow_redirects=False) as upstream:
                data = bytearray()
                async for part in upstream.content.iter_chunked(32768):
                    data.extend(part)
                    if len(data)>262144:
                        raise BillingError("The submission result needs to be reconciled.",503)
                if upstream.status!=200:
                    raise BillingError("The submission result needs to be reconciled.",503)
        except (ClientError,TimeoutError):
            raise BillingError("The submission result needs to be reconciled.",503) from None
        reply = parse_json(data)
        methods = reply.get("methodResponses")
        responses = [call for call in methods if isinstance(call,list) and len(call)==3
                     and call[0]=="EmailSubmission/set" and call[2]==draft.call and isinstance(call[1],dict)] if isinstance(methods,list) else []
        if len(responses)!=1:
            raise BillingError("The submission result needs to be reconciled.",503)
        answer = responses[0][1]
        created = (answer.get("created") or {}).get(draft.creation)
        refused = (answer.get("notCreated") or {}).get(draft.creation)
        if isinstance(created,dict) and isinstance(created.get("id"),str) and not refused:
            await asyncio.to_thread(self.billing.store_submission,batch["id"],created["id"],reply)
        elif (isinstance(refused,dict) and not created and refused.get("type") in
              ("invalidProperties","invalidRecipients","tooManyRecipients","forbidden","overQuota",
               "forbiddenMailFrom","forbiddenToSend","invalidEmail")):
            for recipient in destinations:
                await asyncio.to_thread(self.billing.record_destination,batch["id"],recipient.key,
                                        "rejected-before-relay","submission-refused")
            await asyncio.to_thread(self.billing.store_submission,batch["id"],None,reply)
        else:
            raise BillingError("The submission result needs to be reconciled.",503)
        return web.json_response(reply,headers={"Cache-Control":"no-store"})
