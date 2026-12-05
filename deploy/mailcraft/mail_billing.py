"""Quote the installed MailCraft envelope and reconcile its Ledger reservations."""
from base64 import urlsafe_b64decode, urlsafe_b64encode
from dataclasses import dataclass
from email.parser import BytesHeaderParser
from hashlib import sha256
import hmac
import json
import re
import secrets
import time
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

import psycopg
from psycopg.types.json import Jsonb


DELIVERY_PRICE = {'local': 1, 'relay': 100}
ADDRESS = re.compile(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:[.][A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*")
DOMAIN_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
JMAP_IDENTIFIER = re.compile(r"#[A-Za-z0-9_-]{1,128}|[A-Za-z0-9_-]{1,128}")
SOURCE_IDENTIFIER = re.compile(r"[A-Za-z0-9_-]{1,192}")
MESSAGE_ID = re.compile(r"<([!-;=?-~]{1,250})>")


class BillingError(ValueError):
    def __init__(self, message, status=422):
        super().__init__(message)
        self.status = status


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


def parse_json(data):
    def unique(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise BillingError('Mail requests must have unique fields.')
        return obj
    def nonfinite(_value):
        raise BillingError('Mail requests must contain ordinary JSON values.')
    try:
        result = json.loads(data.decode('utf-8'), object_pairs_hook=unique, parse_constant=nonfinite)
    except (UnicodeError, ValueError, RecursionError) as error:
        raise BillingError('A valid MailCraft request is required.') from error
    if not isinstance(result, dict):
        raise BillingError('A valid MailCraft request is required.')
    return result


def address(value):
    if not isinstance(value, str) or not 3 <= len(value) <= 254:
        raise BillingError('Enter a valid envelope address.')
    user, sep, domain = value.rpartition('@')
    domain = domain.lower()
    if (not sep or len(user) > 64 or not ADDRESS.fullmatch(user)
            or not all(DOMAIN_LABEL.fullmatch(part) for part in domain.split('.'))):
        raise BillingError('Enter a valid envelope address.')
    return user, domain


def message_identifier(values):
    if len(values)!=1 or not isinstance(values[0],str):
        return None
    matched = MESSAGE_ID.fullmatch(values[0].strip())
    if matched and '@' in matched[1]:
        return matched[1]
    return None


def uploaded_message_identifier(headers):
    return message_identifier(BytesHeaderParser().parsebytes(headers).get_all('Message-ID',[]))


@dataclass(frozen=True)
class Destination:
    key: str
    unit: str
    address: str
    observation: str


@dataclass
class Submission:
    document: dict
    call: str
    creation: str
    recipients: list
    digest: str
    account: str
    blob: str | None
    email: str | None


def submission_batch(document):
    methods = document.get('methodCalls')
    if not isinstance(methods, list):
        return None
    changes = []
    for call in methods:
        if not isinstance(call, list) or len(call) != 3:
            continue
        if call[0] == 'EmailSubmission/set':
            changes.append(call)
    if not changes:
        return None
    if len(changes) != 1 or len(methods) not in (1, 2) or methods[-1] is not changes[0]:
        raise BillingError('Review and submit one mail envelope at a time.')
    _, change, method_id = changes[0]
    if not isinstance(change, dict) or not isinstance(method_id, str) or change.keys()-{
        'accountId','create','onSuccessUpdateEmail',
    }:
        raise BillingError('Mail billing requires a new mail submission.')
    created = change.get('create')
    account = change.get('accountId')
    if not isinstance(account,str) or not SOURCE_IDENTIFIER.fullmatch(account):
        raise BillingError('Mail billing requires the submitting mailbox account.')
    if not isinstance(created,dict) or len(created)!=1:
        raise BillingError('Review and submit one mail envelope at a time.')
    key, item = next(iter(created.items()))
    if (not isinstance(item, dict) or item.keys() != {'emailId','identityId','envelope'}
            or not isinstance(item['emailId'], str) or not JMAP_IDENTIFIER.fullmatch(item['emailId'])):
        raise BillingError('Mail billing requires an explicit envelope.')
    blob = None
    email = item['emailId']
    if len(methods) == 2:
        source = methods[0]
        if (not isinstance(source, list) or len(source) != 3 or source[0] != 'Email/import'
                or not isinstance(source[1], dict) or source[1].get('accountId') != change.get('accountId')
                or not isinstance(source[1].get('emails'), dict) or len(source[1]['emails']) != 1
                or item['emailId'] != '#'+next(iter(source[1]['emails']))):
            raise BillingError('The message import must belong to the reviewed submission.')
        imported = next(iter(source[1]['emails'].values()))
        blob = imported.get('blobId') if isinstance(imported,dict) else None
        if not isinstance(blob,str) or not SOURCE_IDENTIFIER.fullmatch(blob):
            raise BillingError('The message import must use an uploaded mail draft.')
        email = None
    elif item['emailId'].startswith('#'):
        raise BillingError('Open the committed draft before submitting it.')
    envelope = item['envelope']
    if not isinstance(envelope, dict) or envelope.keys() != {'mailFrom','rcptTo'}:
        raise BillingError('Mail billing requires an explicit envelope.')
    if not isinstance(envelope['rcptTo'], list) or not 1 <= len(envelope['rcptTo']) <= 100:
        raise BillingError('Choose between one and 100 recipients.')
    return Submission(document,method_id,key,envelope['rcptTo'],sha256(wire(document)).hexdigest(),account,blob,email)


def observation_key(secret, raw):
    user, domain = address(raw)
    return hmac.new(secret,wire(['transport-recipient',user.lower(),domain]),sha256).hexdigest()


def route_quotation(submission, sender, directories, secret):
    local_mailboxes, groups, can_send_local, can_send_external = directories
    sender_local, domain = address(sender)
    envelope = submission.document['methodCalls'][-1][1]['create'][submission.creation]['envelope']
    origin = envelope['mailFrom']
    if (not isinstance(origin, dict) or origin.keys()-{'email','parameters'}
        or origin.get('parameters') is not None or address(origin.get('email')) != (sender_local,domain)):
        raise BillingError('Submit from the mailbox approved for this WebOS account.')
    resolved = {}
    expanded = 0

    def visit(raw, parents=()):
        nonlocal expanded
        expanded += 1
        if expanded > 500 or len(parents) > 12:
            raise BillingError('The recipient list is too large.')
        user, host = address(raw)
        target = user+'@'+host
        arrived = target
        if host == domain:
            lookup = target.lower()
            if not can_send_local:
                raise BillingError('This account is not approved to send local mail.', 403)
            if lookup in groups:
                if lookup in parents:
                    raise BillingError('This recipient group contains a loop.')
                for member in groups[lookup]:
                    visit(member, (*parents,lookup))
                return
            record = local_mailboxes.get(lookup)
            if not record:
                raise BillingError('A local address is unavailable. Check the recipients.')
            mailbox, canonical, arrived = record
            unit, identity, target = 'local', mailbox, canonical
        else:
            if not can_send_external:
                raise BillingError('This account is not approved to send outside mail.', 403)
            unit, identity = 'relay', target.lower()
        key = hmac.new(secret, wire([unit,identity]), sha256).hexdigest()
        resolved.setdefault(key,Destination(key,unit,target,observation_key(secret,arrived)))
        if len(resolved)>100:
            raise BillingError('Choose at most 100 distinct delivery destinations.')

    for recipient in submission.recipients:
        if not isinstance(recipient, dict) or recipient.keys()-{'email','parameters'} or recipient.get('parameters') is not None:
            raise BillingError('Choose ordinary mail envelope recipients.')
        visit(recipient.get('email'))
    if not resolved:
        raise BillingError('Choose one or more deliverable recipients.')
    return sorted(resolved.values(),key=lambda item:item.key)


def unique_routes(destinations):
    return [{'key':item.key,'unit':item.unit,'observation':item.observation} for item in destinations]


class MailBilling:
    def __init__(self, control, worker_service, credential):
        self.control = control
        self.worker_service = worker_service
        self.secret = hmac.new(credential,b'webos mail billing v1',sha256).digest()
        lock = secrets.randbits(62)
        with control.transaction(False) as gateway, psycopg.connect(service=worker_service,connect_timeout=4) as worker:
            gateway.execute('SELECT pg_advisory_xact_lock(?::bigint)',(lock,))
            if worker.execute('SELECT pg_try_advisory_xact_lock(%s::bigint)',(lock,)).fetchone() != (False,):
                raise ValueError('Mail billing and mailbox control must use the same database.')
            if worker.execute("""
                SELECT has_function_privilege(current_user,'webos_mail.finish_delivery(uuid,text,text,text)','EXECUTE')
                  AND NOT has_table_privilege(current_user,'webos_mail.billable_delivery','INSERT,UPDATE,DELETE')
                  AND has_function_privilege(current_user,'webos_mail.bind_submission_queue(text,text,text,text[])','EXECUTE')
                  AND has_function_privilege(current_user,'webos_mail.finish_queued_delivery(text,text,text,text)','EXECUTE')
                  AND has_function_privilege(current_user,'webos_mail.admit_inbound(text,jsonb)','EXECUTE')
                  AND NOT has_function_privilege(current_user,'webos_mail.reserve_outbound(text,uuid,uuid,text,uuid,jsonb,bigint,jsonb,text)','EXECUTE')
                  AND NOT (SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user)
            """).fetchone() != (True,):
                raise ValueError('Use the restricted mail delivery worker role.')

    def _read(self, statement, parameters, *, worker=False):
        service = self.worker_service if worker else self.control.service
        try:
            with psycopg.connect(service=service, connect_timeout=4,
                options='-c search_path=pg_catalog -c lock_timeout=4000 -c statement_timeout=10000') as db:
                return db.execute(statement,parameters).fetchone()[0]
        except psycopg.Error as error:
            if error.sqlstate in ('P4801','P4803','42501'):
                status = {'P4803':409,'42501':403,'P4801':409}[error.sqlstate]
                raise BillingError(error.diag.message_primary,status) from None
            raise BillingError('Mail billing is temporarily unavailable.',503) from error

    def _destinations(self, ticket, binding, draft):
        return route_quotation(draft,binding.address,self.control.delivery_directory(ticket.subject),self.secret)

    def message_key(self, login, identifier):
        return hmac.new(self.secret,wire(['mail-message-id',login.lower(),identifier]),sha256).hexdigest()

    def record_upload(self, ticket, binding, identifier, upload):
        account,blob = (upload.get(name) for name in ('accountId','blobId'))
        if not all(isinstance(value,str) and SOURCE_IDENTIFIER.fullmatch(value) for value in (account,blob)):
            raise BillingError('The mail service did not identify the uploaded draft.',503)
        login = (binding.login or binding.address).lower()
        tag_bytes = hmac.new(self.secret,wire(['mail-upload',ticket.subject,account,blob]),sha256).digest()[:24]
        tag = urlsafe_b64encode(tag_bytes).decode('ascii')
        self._read('select webos_mail.record_source_upload(%s,%s,%s,%s,%s,%s,%s)',
                   (ticket.subject,ticket.sid,tag,login,account,blob,self.message_key(login,identifier)))

    def record_imports(self, ticket, document, result):
        replies = result.get('methodResponses')
        if not isinstance(replies,list):
            return
        for call in document.get('methodCalls',[]):
            if not isinstance(call,list) or len(call)!=3 or call[0]!='Email/import' or not isinstance(call[1],dict):
                continue
            params = call[1]
            account,blobs = params.get('accountId'),params.get('emails')
            if not isinstance(account,str) or not isinstance(blobs,dict):
                continue
            created = next((entry[1].get('created') for entry in replies if isinstance(entry,list)
                and len(entry)==3 and entry[0]=='Email/import' and entry[2]==call[2] and isinstance(entry[1],dict)
                and entry[1].get('accountId')==account),None)
            if not isinstance(created,dict):
                continue
            for key,email in created.items():
                original = blobs.get(key)
                if not isinstance(original,dict) or not isinstance(email,dict):
                    continue
                source = (account,email.get('id'),original.get('blobId'))
                if all(isinstance(value,str) and SOURCE_IDENTIFIER.fullmatch(value) for value in source):
                    self._read('select webos_mail.record_source_draft(%s,%s,%s,%s,%s)',(ticket.subject,ticket.sid,*source))

    def _source(self, ticket, draft):
        return self._read('select webos_mail.outbound_source(%s,%s,%s,%s,%s)',
                          (ticket.subject,ticket.sid,draft.account,draft.blob,draft.email))

    def _token(self, fields):
        data = wire(fields)
        signed = hmac.new(self.secret,data,sha256).digest()
        return urlsafe_b64encode(data+signed).decode('ascii').rstrip('=')

    def _confirm(self, token):
        if not isinstance(token,str) or not re.fullmatch('[A-Za-z0-9_-]{1,2500}',token):
            raise BillingError('Review the delivery quote before sending.',409)
        try:
            raw = urlsafe_b64decode(token+'='*(-len(token)%4))
        except ValueError as error:
            raise BillingError('Review the delivery quote before sending.',409) from error
        if len(raw)<=32 or not hmac.compare_digest(hmac.new(self.secret,raw[:-32],sha256).digest(),raw[-32:]):
            raise BillingError('Review the delivery quote before sending.',409)
        return parse_json(raw[:-32])

    def quote(self, ticket, binding, draft, business):
        try:
            business = str(UUID(business)) if business is not None else None
        except (ValueError, TypeError, AttributeError):
            raise BillingError('Choose the organization that pays for this mail.') from None
        destinations = self._destinations(ticket,binding,draft)
        units = {kind:sum(recipient.unit==kind for recipient in destinations) for kind in DELIVERY_PRICE}
        total = sum(DELIVERY_PRICE[kind]*count for kind,count in units.items())
        funding = self._read('select webos_mail.outbound_funding(%s,%s,%s,%s)',
                             (ticket.subject,ticket.sid,business,total))
        source = self._source(ticket,draft)
        reference = str(uuid4())
        token = self._token({'subject':ticket.subject,'reference':reference,'business':business,'digest':draft.digest,
                             'routes':sha256(wire(unique_routes(destinations))).hexdigest(),'price':total,
                             'source':source,'funding':funding,'expires':int(time.time())+300})
        return {'reference':reference,'confirmation':token,'local':units['local'],'external':units['relay'],
                'externalUnitPrice':100,'total':total,'funding':funding}

    def reserve(self, ticket, binding, draft, token):
        fields = self._confirm(token)
        if fields['subject']!=ticket.subject or fields['digest']!=draft.digest:
            raise BillingError('Review this message and its delivery quote again.',409)
        previous = self._statement(ticket,fields['reference'])
        if previous and previous.get('submissionResponse'):
            return previous,[]
        if fields['expires']<=int(time.time()):
            raise BillingError('The delivery quote expired. Review a new quote.',409)
        destinations = self._destinations(ticket,binding,draft)
        routes = unique_routes(destinations)
        if fields['routes']!=sha256(wire(routes)).hexdigest():
            raise BillingError('The recipient routes changed. Review the current delivery quote.',409)
        source = self._source(ticket,draft)
        if source!=fields.get('source'):
            raise BillingError('The uploaded message changed. Review the delivery quote again.',409)
        result = self._read('select webos_mail.reserve_outbound(%s,%s,%s,%s,%s,%s,%s,%s,%s)',(
            ticket.subject,ticket.sid,fields['reference'],draft.digest,fields['business'],
            Jsonb(routes),fields['price'],Jsonb(fields['funding']),source,
        ))
        return result,destinations

    def _statement(self, ticket, reference):
        try:
            reference = UUID(reference)
        except (TypeError, ValueError, AttributeError):
            raise BillingError('Enter the reviewed mail delivery reference.') from None
        return self._read('select webos_mail.outbound_statement(%s,%s,%s)',(ticket.subject,ticket.sid,reference))

    def statement(self, ticket, reference):
        result = self._statement(ticket,reference)
        if result:
            result.pop('submissionResponse',None)
        return result

    def claim(self, batch):
        return self._read('select webos_mail.claim_dispatch(%s)',(batch,),worker=True)

    def store_submission(self, batch, submission, response):
        return self._read('select webos_mail.record_submission(%s,%s,%s)',(batch,submission,Jsonb(response)),worker=True)

    def record_destination(self, batch, target, outcome, observation):
        return self._read('select webos_mail.finish_delivery(%s,%s,%s,%s)',(batch,target,outcome,observation),worker=True)

    def bind_queue(self, queue, login, identifier, recipients):
        keys = sorted({observation_key(self.secret,recipient) for recipient in recipients})
        return self._read('select webos_mail.bind_submission_queue(%s,%s,%s,%s)',
                          (self.message_key(login,identifier),queue,login,keys),worker=True)

    def observe_queue(self, queue, recipient, outcome, evidence):
        try:
            recipient = observation_key(self.secret,recipient)
        except BillingError:
            # Stalwart can emit delivery events for other applications and addresses.
            return None
        return self._read('select webos_mail.finish_queued_delivery(%s,%s,%s,%s)',
                          (queue,recipient,outcome,evidence),worker=True)

    def admit_inbound(self, queue, sender, recipients):
        directory = self.control.inbound_directory()
        eligible = {}
        for email in recipients:
            recipient = email.lower()
            if recipient not in directory:
                raise BillingError('The outside mail recipient is unavailable.',403)
            owner = directory[recipient]
            if owner is not None:
                eligible.setdefault(owner,recipient)
        if not eligible:
            return True
        if not sender:
            raise BillingError('This return path has no verified delivery reference.',403)
        routes = [{'subject':owner,'key':observation_key(self.secret,recipient),
                   'reference':str(uuid5(NAMESPACE_URL,f'webos:mailqueue:{queue}:{owner}'))}
                  for owner,recipient in sorted(eligible.items())]
        return self._read('select webos_mail.admit_inbound(%s,%s)',(queue,Jsonb(routes)),worker=True)

    def set_budget(self, principal, cap, payer=None):
        if type(cap) is not int or not 0<=cap<2**31:
            raise BillingError('Enter a whole daily receiving limit.')
        if payer is not None:
            try:
                sponsor = str(UUID(payer['sponsorship'])) if payer['sponsorship'] is not None else None
            except (ValueError,TypeError,AttributeError):
                raise BillingError('Choose an outside mail sponsorship.') from None
            payer = Jsonb({'sponsorship':sponsor})
        return self._read('select webos_mail.set_inbound_budget(%s,%s,%s,%s)',(principal.sub,principal.sid,cap,payer))

    def inbound_budget(self, principal):
        return self._read('select webos_mail.inbound_budget(%s,%s)',(principal.sub,principal.sid))

    def payers(self, principal):
        return self._read('select webos_mail.outbound_payers(%s,%s)',(principal.sub,principal.sid))
