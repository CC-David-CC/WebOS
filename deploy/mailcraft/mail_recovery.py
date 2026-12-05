"""Replay authoritative events from the dedicated Stalwart delivery tracer."""
from hashlib import sha256
import json
import os
import re
import stat

from mail_transport import DELIVERY_EVENTS, delivery_observation


TRACE_NAME = re.compile(r'webos-ledger\.\d{4}-\d{2}-\d{2}')
HEADER = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ [A-Z]+ [^()\r\n]+ \(([-a-z.]+)\) ')
STRING = r'"(?:[^"\\\x00-\x1f]|\\(?:["\\rnt]|x[0-9a-f]{2}))*"'
FIELD = re.compile(r'([a-zA-Z]+) = ('+STRING+r'|\[(?:'+STRING+r'(?:, '+STRING+
                   r')*)?\]|[0-9]+(?:ms)?|\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ|\(null\))(?:, |$)')
ESCAPE = re.compile(r'\\(?:["\\rnt]|x[0-9a-f]{2})')
READ_LIMIT = 128*1024
TRACE_FIELDS = {'queueId','queueName','to','hostname','code','reason'}


def observation_from_line(raw, relay_host):
    try:
        line = raw.decode('utf-8').rstrip('\n')
    except UnicodeDecodeError:
        return None
    start = HEADER.match(line)
    if not start or start[1] not in DELIVERY_EVENTS:
        return None
    position = start.end()
    fields = {}
    while position<len(line):
        item = FIELD.match(line,position)
        if not item:
            return None
        key,value = item[1],item[2]
        if key in TRACE_FIELDS:
            if key in fields:
                return None
            if value.startswith('"'):
                value = json.loads(ESCAPE.sub(lambda match: '\\u00'+match[0][2:]
                                              if match[0].startswith('\\x') else match[0],value))
            elif value.isdecimal() and len(value)<=20:
                value = int(value)
            fields[key] = value
        position = item.end()
    return delivery_observation(start[1],fields,'stalwart-file:'+sha256(raw).hexdigest(),relay_host)


class TraceReplay:
    def __init__(self, directory, owner_uid, billing, relay_host):
        if not directory.is_absolute() or type(owner_uid) is not int or owner_uid<0:
            raise ValueError('Use the absolute path and owner UID of the Stalwart delivery trace directory.')
        self.directory = directory
        self.owner_uid = owner_uid
        self.billing = billing
        self.relay_host = relay_host.lower()
        self.offsets = {}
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
        directory = self._open_directory()
        try:
            names = sorted(name for name in os.listdir(directory) if TRACE_NAME.fullmatch(name))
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
            offset = 0
        source.seek(offset)
        for _ in range(4096):
            raw = source.readline(READ_LIMIT+1)
            if len(raw)>READ_LIMIT:
                raise OSError('The Stalwart trace entry exceeds the configured record size.')
            if not raw.endswith(b'\n'):
                break
            observation = observation_from_line(raw,self.relay_host)
            if observation:
                self.billing.observe_queue(*observation)
            self.offsets[name] = identity,source.tell()
