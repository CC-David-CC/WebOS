"""Optional Linux-only standalone gate. No management route on either client transport."""
import asyncio
import json
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import socket
import stat
import struct

from aiohttp import web

from .store import InferenceError

RETRY = {"Retry-After": "5", "Cache-Control": "no-store"}
MESSAGE = "New work is paused. No new work was admitted. Retry after 5 seconds."


def closed(api):
    gate = getattr(api, "drain_gate", None)
    return gate is not None and gate.paused


def require_open(api):
    if closed(api):
        raise InferenceError(503, "service_draining", MESSAGE)


def observe(api, app):
    gate = getattr(api, "drain_gate", None)
    if gate is None:
        return

    @web.middleware
    async def count(request, handler):
        with gate.work():
            return await handler(request)

    app.middlewares.append(count)


def outstanding(store):
    # Single statement snapshot. A missing table, grant or unknown status must
    # never turn into a positive observation of quiescence.
    with store.transaction() as db:
        return db.execute("""
            SELECT EXISTS (
                SELECT FROM request WHERE status IS NULL OR status NOT IN
                ('completed','failed','cancelled','interrupted','insufficient_cc','tier_busy')
            ) AS requests,
            EXISTS (SELECT FROM meter_order WHERE settled_at IS NULL) AS unsettled,
            EXISTS (SELECT FROM checkpoint_move WHERE status IS NULL OR status NOT IN
                    ('posted','released')) AS transfers,
            EXISTS (SELECT FROM fleet_job WHERE request_id IS NULL AND NOT cancelled
                    AND expires > now()) AS waiting_jobs
        """).fetchone()


class Gate:
    """All transitions and registration run on the same event loop without awaits."""

    def __init__(self, api, directory):
        self.api = api
        self.directory = Path(directory)
        self.paused = True
        self.stopping = False
        self.epoch = secrets.token_hex(16)
        self.active = self.sequence = 0

    @contextmanager
    def work(self):
        self.active += 1
        self.sequence += 1
        try:
            yield
        finally:
            self.active -= 1
            self.sequence += 1

    async def shutdown(self, app):
        self.stopping = self.paused = True
        self.epoch = secrets.token_hex(16)

    async def owner(self, app):
        import fcntl

        path = self.directory
        if not path.is_absolute() or path.resolve(strict=True) != path:
            raise RuntimeError("Use an absolute dedicated drain directory without symlinks")
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            info = os.fstat(fd)
            if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
                raise RuntimeError("Drain directory must be service owned with mode 0700")
            # Take the lock before startup recovery and through all other cleanup.
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.path = Path(f"/proc/self/fd/{fd}/drain.sock")
            yield
        finally:
            os.close(fd)

    async def control(self, app):
        # The directory lock excludes other cooperating owners. Never replace
        # an unrelated file, even after a crash.
        try:
            old = self.path.lstat()
        except FileNotFoundError:
            pass
        else:
            if not stat.S_ISSOCK(old.st_mode) or old.st_uid != os.geteuid():
                raise RuntimeError("Unexpected drain control file")
            self.path.unlink()
        server = await asyncio.start_unix_server(self.client, self.path, limit=128)
        try:
            self.path.chmod(0o600)
            yield
        finally:
            await self.shutdown(app)
            server.close()
            await server.wait_closed()
            self.path.unlink(missing_ok=True)

    async def client(self, reader, writer):
        try:
            sock = writer.get_extra_info("socket")
            _, uid, _ = struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            if uid not in (0, os.geteuid()):
                return
            line = await asyncio.wait_for(reader.readline(), 2)
            if not line.endswith(b"\n"):
                return
            result = await self.command(line[:-1].decode("ascii"))
            writer.write(json.dumps(result).encode() + b"\n")
            await asyncio.wait_for(writer.drain(), 2)
        except (ValueError, TimeoutError, OSError):
            pass
        finally:
            writer.close()

    def state(self):
        return dict(epoch=self.epoch, paused=self.paused, stopping=self.stopping)

    def background(self):
        from . import chatlink
        return bool(self.api.pending or self.api.fleet_tasks or chatlink.TASKS
                    or self.api.active_copies)

    async def command(self, line):
        if line != "status":
            if self.stopping or line not in ("drain " + self.epoch, "resume " + self.epoch):
                return dict(error="stale_or_invalid")
            self.paused = line.startswith("drain ")
            self.epoch = secrets.token_hex(16)
            return self.state()

        # Work may finish between SQL snapshot creation and result delivery.
        # Require both event-loop observations to be idle in the same epoch.
        epoch, sequence = self.epoch, self.sequence
        busy_before = self.active or self.background()
        try:
            flags = await asyncio.to_thread(outstanding, self.api.store)
        except InferenceError:
            return dict(self.state(), idle=False, error="database_unavailable")
        background = self.background()
        stable = epoch == self.epoch and sequence == self.sequence
        idle = (self.paused and not self.stopping and stable and not self.active
                and not busy_before and not background and not any(flags.values()))
        return dict(self.state(), active=self.active, background=background,
                    outstanding=flags, stable=stable, idle=idle)
