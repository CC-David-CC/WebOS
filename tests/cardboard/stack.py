"""Disposable PostgreSQL cluster and packaged server. Never takes a user DSN."""

import getpass
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

import psycopg


class Stack:
    def __init__(self, backend, site, folder, port=18475, python=sys.executable, *, management=False):
        self.management = management
        self.backend, self.site = Path(backend).resolve(), Path(site).resolve()
        self.root = Path(folder).resolve()
        self.port, self.python = port, python
        self.origin = f"http://127.0.0.1:{port}"
        self.process = None
        self.private = self.root / "private"
        self.socket = self.root / "socket"
        self.data = self.root / "pg"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("PG", "WEBOS_", "PYTHONPATH"))}
        self.env.update(
            PGDATA=str(self.data),
            PGHOST=str(self.socket),
            PGPORT="56165",
            PGDATABASE="cardboard_qualification",
            PGUSER=getpass.getuser(),
        )
        self.epoch = 0

    def db(self, role=None, autocommit=False):
        return psycopg.connect(
            host=str(self.socket),
            port=56165,
            dbname=self.env["PGDATABASE"],
            user=role or self.env["PGUSER"],
            autocommit=autocommit,
            connect_timeout=4,
        )

    def command(self, *args):
        with (self.root / "setup.log").open("a") as log:
            print(*args, file=log, flush=True)
            subprocess.run(list(map(str, args)), env=self.env, stdout=log, stderr=log, check=True)

    def start_db(self):
        self.command("pg_ctl", "-w", "-l", self.root / "postgres.log", "start")

    def stop_db(self):
        self.command("pg_ctl", "-w", "-m", "fast", "stop")

    def cluster(self):
        os.umask(0o077)
        self.socket.mkdir()
        if len(str(self.socket)) > 84 or "'" in str(self.socket):
            raise ValueError("Choose a shorter private working path for the socket.")
        self.command(
            "initdb",
            "-D",
            self.data,
            "--no-instructions",
            "--encoding=UTF8",
            "--locale=C.UTF-8",
            "--auth-local=trust",
            "--auth-host=reject",
        )
        with (self.data / "postgresql.conf").open("a") as config:
            config.write(
                "\nlisten_addresses=''\nport=56165\nunix_socket_directories='"
                + str(self.socket)
                + "'\nunix_socket_permissions=0700\n"
            )
        self.start_db()
        self.command("createdb", self.env["PGDATABASE"])

    def init(self, install_app):
        self.cluster()
        self.command(
            self.python,
            Path(__file__).with_name("provision.py"),
            self.backend,
            self.private,
            "--port",
            self.port,
            *([] if install_app else ["--without-cardboard"]),
        )
        # Rehearse the catalog with its released previews in this new test cluster only.
        apps = json.loads((self.site / "viewer-profile.json").read_bytes()).get("accountCanaries", [])
        with self.db() as db:
            db.execute(
                "INSERT INTO webos_files.released_app SELECT unnest(%s::text[]) ON CONFLICT DO NOTHING",
                (apps,),
            )

    def start(self, backend=None, site=None):
        if self.process is not None:
            raise RuntimeError("Server already running")
        b, v = backend or self.backend, site or self.site
        env = {k: val for k, val in self.env.items() if not k.startswith("PG")}
        env.update(
            PGSERVICEFILE=str(self.private / "services.conf"),
            PYTHONPATH=str(b / "packages"),
            WEBOS_ACCOUNT_CANARIES=",".join(
                json.loads((v / "viewer-profile.json").read_bytes()).get("accountCanaries", [])
            ),
        )
        args = [
            self.python,
            "-B",
            b / "run_development.py",
            "--port",
            str(self.port),
            "--public-root",
            v,
            "--private-root",
            self.private / "gateway",
            "--postgres-service",
            "cb_issuer",
            "--postgres-issuer-dir",
            self.private / "issuer",
            "--postgres-homes-service",
            "cb_files",
            "--postgres-file-tree",
            "--postgres-admission",
        ]
        if self.management:
            env["WEBOS_ACCOUNT_MANAGEMENT"] = "1"
            args.extend(["--postgres-management-service", "cb_management"])
        with (self.root / "server.log").open("a") as log:
            print("start", time.time(), *args, file=log, flush=True)
            self.process = subprocess.Popen(args, cwd=self.root, env=env, stdout=log, stderr=log)
        for _ in range(180):
            if self.process.poll() is not None:
                break
            try:
                with urllib.request.urlopen(self.origin + "/viewer-profile.json", timeout=1) as response:
                    if response.read() == (v / "viewer-profile.json").read_bytes():
                        self.epoch += 1
                        return self.process.pid
            except OSError:
                pass
            time.sleep(0.1)
        raise RuntimeError("Could not start the packaged gateway. Check " + str(self.root / "server.log"))

    def stop(self):
        if self.process is None:
            return
        self.process.terminate()
        self.process.wait(timeout=30)
        self.process = None

    def restart(self):
        self.stop()
        return self.start()

    @contextmanager
    def restored(self):
        """Restore a copy to another postmaster, database and private issuer."""
        self.stop()
        database = self.env["PGDATABASE"]
        dump = self.root / "study.dump"
        self.command("pg_dump", "-Fc", "-f", dump, database)
        other = Stack(self.backend, self.site, self.root / "restore", self.port, self.python)
        other.env["PGDATABASE"] = database + "_restored"
        other.root.mkdir(mode=0o700)
        try:
            other.cluster()
            with self.db() as source, other.db() as dest:
                roles = source.execute(
                    "SELECT rolname FROM pg_roles WHERE starts_with(rolname,'cb_')"
                ).fetchall()
                for (role,) in roles:
                    dest.execute(
                        psycopg.sql.SQL("CREATE ROLE {} LOGIN NOSUPERUSER NOBYPASSRLS").format(
                            psycopg.sql.Identifier(role)
                        )
                    )
                (original,) = source.execute("SELECT system_identifier FROM pg_control_system()").fetchone()
                (copy,) = dest.execute("SELECT system_identifier FROM pg_control_system()").fetchone()
                assert copy != original
            other.command("pg_restore", "--exit-on-error", "--dbname=" + other.env["PGDATABASE"], dump)
            shutil.copytree(self.private, other.private)
            conf = other.private / "services.conf"
            conf.write_text(
                conf.read_text()
                .replace("dbname=" + database + "\n", "dbname=" + other.env["PGDATABASE"] + "\n")
                .replace("host=" + str(self.socket) + "\n", "host=" + str(other.socket) + "\n")
            )
            other.start()
            yield (
                other,
                {
                    "from": database,
                    "to": other.env["PGDATABASE"],
                    "distinctClusters": [str(original), str(copy)],
                    "sha256": hashlib.sha256(dump.read_bytes()).hexdigest(),
                },
            )
        finally:
            other.stop()
            if (other.data / "postmaster.pid").is_file():
                other.stop_db()
            self.start()

    @contextmanager
    def running(self, install_app=True):
        self.root.mkdir(parents=True, mode=0o700)
        try:
            self.init(install_app)
            self.start()
            yield self
        finally:
            self.stop()
            if (self.data / "postmaster.pid").is_file():
                self.stop_db()
