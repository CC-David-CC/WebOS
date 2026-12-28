"""Provision a fresh loopback-only qualification database from the packaged migrations."""

import argparse
import os
import subprocess
import sys
import uuid
from pathlib import Path

import psycopg
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def provision(backend, private, port, cardboard=True):
    os.umask(0o077)
    sys.path.insert(0, str(backend / "packages"))
    from webos_accounts import jose

    private.mkdir(parents=True, exist_ok=True)
    keydir = private / "issuer"
    keydir.mkdir(exist_ok=True)
    keyfile = keydir / "issuer.pem"
    if not keyfile.exists():
        key = ec.generate_private_key(ec.SECP256R1())
        keyfile.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
            )
        )
    key = serialization.load_pem_private_key(keyfile.read_bytes(), None)
    thumbprint = jose.thumbprint(jose.public_jwk(key))
    roles = {
        name + "_role": "cb_" + name
        for name in ("issuer", "management", "files", "compute", "ledger", "renewal", "mail", "mail_worker", "chat")
    }
    roles.update(runtime_role=roles["issuer_role"], storage_role=roles["files_role"])
    host = os.environ["PGHOST"]
    assert host.startswith("/") and os.environ["PGDATABASE"].startswith("cardboard")
    with psycopg.connect("") as db:
        assert db.execute(
            "SELECT inet_server_addr() IS NULL AND current_setting('listen_addresses')=''"
        ).fetchone() == (True,)
        for role in sorted(set(roles.values())):
            if not db.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)).fetchone():
                db.execute(
                    psycopg.sql.SQL("CREATE ROLE {} LOGIN NOSUPERUSER NOBYPASSRLS").format(
                        psycopg.sql.Identifier(role)
                    )
                )
            assert db.execute(
                "SELECT NOT (rolsuper OR rolbypassrls OR rolcreaterole) FROM pg_roles WHERE rolname=%s",
                (role,),
            ).fetchone() == (True,)
    (private / "services.conf").write_text(
        "".join(
            f"[{role}]\nhost={host}\nport={os.environ['PGPORT']}\ndbname={os.environ['PGDATABASE']}\nuser={role}\n"
            for role in sorted(set(roles.values()))
        )
    )
    owner = "user:" + str(uuid.uuid4())
    options = dict(roles, origin=f"http://127.0.0.1:{port}", thumbprint=thumbprint, owner_subject=owner)
    common = ["psql", "-qX", "-v", "ON_ERROR_STOP=1"]
    for k, v in options.items():
        common.extend(["-v", k + "=" + v])

    def sql(s):
        subprocess.run(common + ["-c", s], check=True)

    def migrate(folder, start=1, end=999):
        for item in sorted((backend / folder).glob("[0-9][0-9][0-9]_*.*sql")):
            if start <= int(item.name[:3]) <= end:
                print(item.relative_to(backend), flush=True)
                subprocess.run(common + ["-f", str(item)], check=True)

    accounts = "migrations/postgres"
    migrate(accounts, 1, 4)
    sql(
        f"INSERT INTO webos_identity.account(subject, username, password_hash, created) VALUES ('{owner}', 'cboperator', 'disabled-qualification-login', extract(epoch from clock_timestamp())::bigint)"
    )
    migrate(accounts, 5, 8)
    migrate("migrations/ledger/postgres")
    migrate(accounts, 9)
    migrate("migrations/storage/postgres")
    migrate("webos_chat_backend/migrations")
    # Exercise native team and Records APIs beside this private app.
    migrate("webos_records_backend/migrations", 1, 15)
    # Community programs reference crew assignments. The later shift relief module
    # depends on the full Field Service stack and is outside this fixture.
    migrate("webos_shifts_backend/migrations", 1, 9)
    migrate("webos_childcare_backend/migrations")
    migrate("webos_contracts_backend/migrations")
    migrate("webos_records_backend/migrations", 16)
    sql("INSERT INTO webos_teams.registered_access VALUES (true)")
    sql("INSERT INTO webos_files.released_app VALUES ('records')")
    if cardboard:
        migrate("webos_cardboard_backend/migrations")
    if cardboard and (backend / "webos_cardboard_backend").is_dir():
        sql("INSERT INTO webos_files.released_app VALUES ('cardboard-studio')")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("private", type=Path)
    parser.add_argument("--port", type=int, default=18473)
    parser.add_argument("--without-cardboard", action="store_true")
    args = parser.parse_args()
    provision(args.backend.resolve(), args.private.resolve(), args.port, not args.without_cardboard)
