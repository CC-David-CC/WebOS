"""Replay authoritative events from the dedicated Stalwart delivery tracer."""
from collections import Counter, deque
from dataclasses import dataclass, field
from hashlib import sha256
from ipaddress import ip_address
import json
import os
import re
import stat

from mail_transport import DELIVERY_EVENTS, delivery_observation


TRACE_NAME = re.compile(r'webos-ledger\.\d{4}-\d{2}-\d{2}')
HEADER = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ [A-Z]+ [^()\r\n]+ \(([-a-z.]+)\) ')
STRING = r'"(?:[^"\\\x00-\x1f]|\\(?:["\\rnt]|x[0-9a-f]{2}))*"'
ATOM = r'(?:'+STRING+r'|[a-zA-Z0-9.:+/%-]+|\(null\))'
ARRAY = r'\[(?:'+ATOM+r'(?:, '+ATOM+r')*)?\]'
NESTED = r'[A-Za-z][A-Za-z0-9 :/-]+ \([-a-z.]+\) \{ [a-zA-Z]+ = '+ATOM+r'(?:, [a-zA-Z]+ = '+ATOM+r')* \}'
FIELD = re.compile(r'([a-zA-Z]+) = ('+STRING+'|'+ARRAY+'|'+NESTED+'|'+ATOM+r')(?:, |$)')
ESCAPE = re.compile(r'\\(?:["\\rnt]|x[0-9a-f]{2})')
READ_LIMIT = 128*1024
TRACE_FIELDS = {'queueId','queueName','to','hostname','code','reason','domain','ip','remoteIp','details','total'}
TRACE_BOUNDARIES = {'server.startup','server.shutdown','telemetry.log-error'}
BEFORE_RECIPIENT_FAILURES = ('delivery.greeting-failed','delivery.start-tls-error',
                             'delivery.implicit-tls-error','delivery.auth-failed')
RETRY_TRACE_EVENTS = (
    'queue.authenticated-message-queued',
    'delivery.attempt-start','delivery.attempt-end','delivery.domain-delivery-start',
    'delivery.ip-lookup','delivery.connect','delivery.connect-error','delivery.rcpt-to-failed',
    *BEFORE_RECIPIENT_FAILURES,'delivery.dsn-perm-fail','delivery.completed',
    'server.startup','server.shutdown','telemetry.log-error',
)
TRACE_EVENTS = frozenset((*DELIVERY_EVENTS,*RETRY_TRACE_EVENTS))


def trace_event(raw):
    try:
        line = raw.decode('utf-8').rstrip('\n')
    except UnicodeDecodeError:
        return None
    start = HEADER.match(line)
    if not start or start[1] not in TRACE_EVENTS:
        return None
    position = start.end()
    fields = {}
    while position<len(line):
        item = FIELD.match(line,position)
        if not item:
            return start[1],None
        key,value = item[1],item[2]
        if key in TRACE_FIELDS:
            if key in fields:
                return start[1],None
            if value.startswith('"'):
                value = json.loads(ESCAPE.sub(lambda match: '\\u00'+match[0][2:]
                                              if match[0].startswith('\\x') else match[0],value))
            elif value.startswith('['):
                if key=='to':
                    try:
                        value = json.loads(value)
                    except json.JSONDecodeError:
                        return start[1],None
                elif key=='ip':
                    value = value[1:-1].split(', ') if len(value)>2 else []
            elif value.isdecimal() and len(value)<=20:
                value = int(value)
            fields[key] = value
        position = item.end()
    return start[1],fields


@dataclass
class DomainConnection:
    candidates: Counter | None = None
    refused: Counter = field(default_factory=Counter)
    connected: Counter = field(default_factory=Counter)
    failed_before_recipient: bool = False

    def ended_before_recipient(self):
        if not self.candidates:
            return False
        if self.connected:
            # These Stalwart errors leave the SMTP session before RCPT TO.
            return (self.failed_before_recipient and self.connected.total()==1
                    and (self.connected+self.refused)<=self.candidates)
        return self.refused==self.candidates


@dataclass
class RetryHistory:
    recipients: set
    failed_attempts: Counter = field(default_factory=Counter)
    other_activity: set = field(default_factory=set)
    attempt: dict | None = None
    connections: dict = field(default_factory=dict)
    active_domain: str | None = None
    terminal: dict = field(default_factory=dict)
    expired: set = field(default_factory=set)
    complete: bool = False


def recipient_domain(address):
    return address.rpartition('@')[2].lower()


def endpoint_ips(items):
    if not isinstance(items,list) or not items:
        return None
    try:
        return Counter(str(ip_address(item)) for item in items)
    except ValueError:
        return None


class RetryTrace:
    """Require positive failures for every known relay address in every recorded attempt."""
    def __init__(self, relay_host):
        self.relay_host = relay_host
        self.histories = {}

    def observe(self, kind, fields):
        if kind in TRACE_BOUNDARIES or fields is None:
            self.histories.clear()
            return []
        queue = fields.get('queueId')
        if type(queue) is not int or not 0<queue<2**64:
            return []
        recipient = fields.get('to')
        if kind=='queue.authenticated-message-queued' and isinstance(recipient,list):
            self.histories[queue] = RetryHistory({value.lower() for value in recipient if isinstance(value,str)})
            return []
        history = self.histories.get(queue)
        if not history:
            return []
        if kind=='delivery.completed':
            history.complete = True
        if fields.get('queueName')!='remote':
            if history.complete and history.attempt is None:
                self.histories.pop(queue,None)
            return []
        if kind=='delivery.attempt-start':
            if history.attempt is not None or not isinstance(recipient,list):
                self.histories.pop(queue,None)
            else:
                history.attempt = {address.lower():recipient_domain(address) for address in recipient
                                   if isinstance(address,str) and address.lower() in history.recipients}
                history.connections = {}
                history.active_domain = None
            return []
        if history.attempt is None:
            return []
        domain = history.active_domain if kind=='delivery.auth-failed' else fields.get('domain')
        if kind in ('delivery.rcpt-to','delivery.rcpt-to-rejected','delivery.rcpt-to-failed','delivery.delivered'):
            if isinstance(recipient,str):
                history.other_activity.add(recipient_domain(recipient))
        elif kind=='delivery.domain-delivery-start' and domain:
            history.active_domain = domain
            if domain in history.connections:
                history.other_activity.add(domain)
            else:
                history.connections[domain] = DomainConnection()
        elif kind in ('delivery.ip-lookup','delivery.connect','delivery.connect-error',*BEFORE_RECIPIENT_FAILURES) and domain in history.connections:
            connection = history.connections[domain]
            if fields.get('hostname')!=self.relay_host:
                history.other_activity.add(domain)
            elif kind=='delivery.ip-lookup':
                candidates = endpoint_ips(fields.get('ip'))
                if not candidates or connection.candidates:
                    history.other_activity.add(domain)
                else:
                    connection.candidates = candidates
            elif kind in ('delivery.connect','delivery.connect-error'):
                endpoints = endpoint_ips([fields.get('remoteIp')])
                if endpoints:
                    socket_results = connection.connected if kind=='delivery.connect' else connection.refused
                    socket_results.update(endpoints)
                else:
                    history.other_activity.add(domain)
            elif connection.connected.total()==1 and not connection.failed_before_recipient:
                connection.failed_before_recipient = True
            else:
                history.other_activity.add(domain)
        elif kind=='delivery.failed' and isinstance(recipient,str):
            history.expired.add(recipient.lower())
        elif kind=='delivery.dsn-perm-fail' and isinstance(recipient,str):
            retries = fields.get('total')
            if type(retries) is int and retries>0 and fields.get('hostname')==self.relay_host:
                history.terminal[recipient.lower()] = retries
        elif kind=='delivery.attempt-end':
            return self._close_attempt(queue,history)
        return []

    def _close_attempt(self, queue, history):
        release = []
        for recipient,domain in history.attempt.items():
            connection = history.connections.get(domain)
            if domain in history.other_activity:
                continue
            if connection is not None:
                if connection.ended_before_recipient():
                    history.failed_attempts[recipient] += 1
                else:
                    history.other_activity.add(domain)
            elif recipient in history.expired and history.terminal.get(recipient)==history.failed_attempts[recipient]:
                release.append((str(queue),recipient))
        history.attempt = None
        history.terminal.clear()
        history.expired.clear()
        if history.complete:
            self.histories.pop(queue,None)
        return release


class TraceReplay:
    def __init__(self, directory, owner_uid, billing, relay_host):
        if not directory.is_absolute() or type(owner_uid) is not int or owner_uid<0:
            raise ValueError('Use the absolute path and owner UID of the Stalwart delivery trace directory.')
        self.directory = directory
        self.owner_uid = owner_uid
        self.billing = billing
        self.relay_host = relay_host.lower()
        self.offsets = {}
        self.retries = RetryTrace(self.relay_host)
        self.pending_releases = deque()
        descriptor = self._open_directory()
        os.close(descriptor)

    def _trusted(self, info):
        return info.st_uid==self.owner_uid and not info.st_mode&(stat.S_IWGRP|stat.S_IWOTH)

    def _open_directory(self):
        descriptor = os.open(self.directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            if not self._trusted(os.fstat(descriptor)):
                raise OSError('The Stalwart delivery trace directory has an unexpected owner or permissions.')
        except BaseException:
            os.close(descriptor)
            raise
        return descriptor

    def replay(self):
        self._release_finished_retries()
        directory = self._open_directory()
        try:
            names = sorted(name for name in os.listdir(directory) if TRACE_NAME.fullmatch(name))
            if self.offsets.keys()-set(names):
                self.retries.histories.clear()
            self.offsets = {name:self.offsets[name] for name in names if name in self.offsets}
            for name in names:
                try:
                    descriptor = os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=directory)
                except FileNotFoundError:
                    continue
                with os.fdopen(descriptor,'rb') as source:
                    self._replay_file(name,source)
        finally:
            os.close(directory)

    def _replay_file(self, name, source):
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or not self._trusted(info):
            raise OSError('The Stalwart delivery trace file has an unexpected owner or permissions.')
        identity = (info.st_dev,info.st_ino)
        last,offset = self.offsets.get(name,(None,0))
        if last!=identity or offset>info.st_size:
            if last is not None:
                self.retries.histories.clear()
            offset = 0
        source.seek(offset)
        for _ in range(4096):
            raw = source.readline(READ_LIMIT+1)
            if len(raw)>READ_LIMIT:
                raise OSError('The Stalwart trace entry exceeds the configured record size.')
            if not raw.endswith(b'\n'):
                break
            event = trace_event(raw)
            if event:
                kind,fields = event
                evidence = 'stalwart-file:'+sha256(raw).hexdigest()
                if fields is not None and kind in DELIVERY_EVENTS:
                    observation = delivery_observation(kind,fields,evidence,self.relay_host)
                    if observation:
                        self.billing.observe_queue(*observation)
                for queue,recipient in self.retries.observe(kind,fields):
                    self.pending_releases.append((queue,recipient,evidence))
            self.offsets[name] = identity,source.tell()
            self._release_finished_retries()

    def _release_finished_retries(self):
        while self.pending_releases:
            queue,recipient,evidence = self.pending_releases[0]
            self.billing.observe_queue(queue,recipient,'rejected-before-relay',evidence)
            self.pending_releases.popleft()
