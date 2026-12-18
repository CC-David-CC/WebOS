"""Run the signed offer and accounting regression on a throwaway local PostgreSQL cluster."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import psycopg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "platform/ledger/src"))
from webos_ledger.ledger import LedgerError
from webos_ledger.postgres import PostgresLedgerGateway


def migrate(db, component, *numbers):
    directory = ROOT / "platform" / component / "migrations/postgres"
    for number in numbers:
        (path,) = directory.glob(f"{number:03}_*.sql")
        db.execute(path.read_text())


def exercise(db):
    migrate(db, "accounts", 1, 3, 6, 7, 8)
    migrate(db, "ledger", 1, 2, 4, 5, 7, 8, 9, 11, 12)
    migrate(db, "accounts", 9, 11, 14, 16, 17, 18)
    db.execute("""
        CREATE ROLE ledger_test LOGIN;
        GRANT USAGE ON SCHEMA webos_credit, webos_ledger TO ledger_test;
        GRANT EXECUTE ON FUNCTION webos_ledger.bound_authority(),
            webos_ledger.account_command(text,uuid,jsonb,boolean),
            webos_credit.public_offer(),
            webos_credit.publish_offer(text,uuid,uuid,uuid,integer,integer) TO ledger_test;
        INSERT INTO webos_identity.authority VALUES (true,1,'https://test.invalid',repeat('x',43));
        INSERT INTO webos_identity.account(subject,username,password_hash,created)
            VALUES ('owner','trialsigned','unused',1),('other','trialother','unused',1);
        INSERT INTO webos_ledger.treasury VALUES(1,'owner');
        INSERT INTO webos_ledger.wallet VALUES('treasury',NULL,'treasury');
        WITH issuance AS (
            INSERT INTO webos_ledger.operations(reference,kind,amount,description,status,created_at,finished_at)
            VALUES('treasury:issuance','issue',9000000000000000000,'Issuance','posted',1,1) RETURNING seq,amount
        )
        INSERT INTO webos_ledger.movements(operation,destination,amount) SELECT seq,'treasury',amount FROM issuance;
        INSERT INTO webos_credit.renewal_policy VALUES(true);
    """)
    print("Installed the prior releases in a private PostgreSQL cluster")
    gateway = PostgresLedgerGateway("synthetic", "https://test.invalid", "x" * 43)
    assert gateway.intro_offers

    def one(query, *args):
        return db.execute(query, args).fetchone()[0]

    def identity(name, index):
        sid = uuid4()
        db.execute("""
            INSERT INTO webos_identity.registered_session
            VALUES(%s,%s,%s,0,extract(epoch FROM now())::bigint+600,repeat('x',43),repeat('y',43))
        """, (str(index) * 43, sid, name))
        return SimpleNamespace(kind="registered", sub=name, sid=str(sid))

    owner, other = identity("owner", 1), identity("other", 2)

    def offer():
        public = one("SELECT webos_credit.public_offer()")
        statement = gateway.dispatch(owner, {"resource": "ledger", "operation": "statement", "treasury": True})
        assert statement["introOffer"] == public
        return public

    def proposal(previous, amount, periods=1):
        return dict(resource="ledger", operation="publish-intro-offer", reference=str(uuid4()),
                    previous=previous, expectedWelcome=amount, periods=periods, recoveryDays=1)

    def refuse(actor, request):
        try:
            gateway.dispatch(actor, request)
        except LedgerError:
            return
        raise AssertionError("Accepted an invalid or unreviewed offer")

    def signup(name, displayed):
        with db.transaction():
            db.execute("SELECT set_config('webos_credit.quoted_offer',%s,true)", (displayed,))
            db.execute("""
                INSERT INTO webos_identity.account(subject,username,password_hash,created)
                VALUES(%s,%s,'unused',extract(epoch FROM now())::bigint)
            """, (name, name))

    def check_grant(name, amount, reserved=0):
        for _ in range(2):
            db.execute("SELECT webos_credit.finish_signup(%s)", (name,))
            assert one("SELECT webos_ledger.signup_credit(%s)->>'amount'", name) == str(amount)
        assert db.execute("""
            SELECT o.amount,m.amount,w.balance,w.held FROM webos_ledger.operations o
            JOIN webos_ledger.movements m ON m.operation=o.seq
            JOIN webos_ledger.wallets w ON w.id=m.destination
            WHERE o.subject=%s AND o.kind='grant' AND o.status='posted'
            AND m.source='treasury' AND w.id='trial:'||o.subject
        """, (name,)).fetchall() == [(amount, amount, amount, reserved)]

    def treasury():
        return one("SELECT balance FROM webos_ledger.wallets WHERE id='treasury'")

    assert offer() is None
    refuse(owner, proposal(None, "10000000"))
    starter = gateway.dispatch(owner, proposal(None, "10000"))
    signup("firstmember", starter["id"])
    check_grant("firstmember", 10_000)
    prior = gateway.dispatch(owner, proposal(starter["id"], "100000"))
    signup("oldmember", prior["id"])
    check_grant("oldmember", 100_000)
    signup("slowmember", prior["id"])
    assert offer()["welcome"] == "100000"
    prior_balance = treasury()
    refuse(owner, proposal(prior["id"], "10000000"))
    migrate(db, "ledger", 13)
    migrate(db, "accounts", 19)
    current = offer()
    assert current["id"] == prior["id"] and current["welcome"] == "100000"
    assert current["nextWelcome"] == "10000000" and treasury() == prior_balance
    print("PASS staged proposal leaves the current offer and all balances unchanged")
    for invalid in ("100000", "10000", 10_000_000, "10000001", "10,000,000", None):
        refuse(owner, proposal(prior["id"], invalid))
    terms = proposal(prior["id"], "10000000")
    refuse(owner, dict(terms, previous=starter["id"]))
    refuse(other, terms)
    refuse(SimpleNamespace(kind="registered", sub=owner.sub, sid=str(uuid4())), terms)
    refuse(SimpleNamespace(kind="guest", sub=owner.sub, sid=owner.sid), terms)
    assert current == offer()
    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = pool.map(lambda _: gateway.dispatch(owner, terms), range(2))
    assert first == second
    live = first
    assert live["current"] and gateway.dispatch(owner, terms) == live
    refuse(owner, dict(terms, periods=2))
    refuse(owner, dict(terms, reference=str(uuid4())))
    assert offer() == {**current, "id": live["id"], "welcome": "10000000", "serviceAvailable": "10000000"}
    assert treasury() == prior_balance
    print("PASS concurrent publication with one reference, rejected stale offers and sessions")
    try:
        signup("staleform", prior["id"])
    except psycopg.Error as error:
        assert error.sqlstate == "WC412"
    else:
        raise AssertionError("A stale form created an account")
    assert not one("SELECT EXISTS(SELECT FROM webos_identity.subject WHERE subject='staleform')")
    check_grant("slowmember", 100_000)
    check_grant("oldmember", 100_000)
    check_grant("firstmember", 10_000)
    signup("newmember", live["id"])
    with ThreadPoolExecutor(max_workers=2) as pool:
        def finish(_):
            with psycopg.connect(db.info.dsn) as second_db:
                second_db.execute("SELECT webos_credit.finish_signup('newmember')")
        list(pool.map(finish, range(2)))
    check_grant("newmember", 10_000_000)
    assert treasury() == prior_balance - 100_000 - 10_000_000
    print("PASS stale signup rejected, pending signup and two older receipts preserved, one new grant")
    protected = gateway.dispatch(owner, proposal(live["id"], "10000000", periods=3))
    assert offer()["protected"] == "400" and offer()["serviceAvailable"] == "9999600"
    signup("promisedmember", protected["id"])
    check_grant("promisedmember", 10_000_000, reserved=400)
    assert one("SELECT sum(balance) FROM webos_ledger.wallets") == 9_000_000_000_000_000_000
    print("PASS protected renewals and unchanged total supply")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", type=Path, required=True, help="PostgreSQL 15+ binary directory")
    binaries = parser.parse_args().pg_bin.resolve(strict=True)
    if not __debug__:
        raise RuntimeError("Enable assertions")
    env = {key: value for key, value in os.environ.items() if not key.startswith("PG")}
    with TemporaryDirectory(prefix="signup-", dir="/tmp") as folder, patch.dict(os.environ, env, clear=True):
        cluster = Path(folder) / "database"
        service = Path(folder) / "pg_service.conf"
        service.write_text(f"[synthetic]\nhost={folder}\ndbname=postgres\nuser=ledger_test\nport=5432\n")
        os.environ["PGSERVICEFILE"] = str(service)

        def run(command, *args):
            subprocess.run([binaries / command, "-D", cluster, *args], stdout=subprocess.DEVNULL,
                           check=True, timeout=60)

        run("initdb", "-U", "migration_test", "--auth-local=trust", "--auth-host=reject",
            "--no-locale", "-E", "UTF8", "--no-sync")
        run("pg_ctl", "-l", str(Path(folder) / "cluster.log"), "-w", "-o",
            f"-p 5432 -k {folder} -c listen_addresses='' -c unix_socket_permissions=0700", "start")
        try:
            with psycopg.connect(host=folder, user="migration_test", dbname="postgres",
                                 port=5432, autocommit=True) as db:
                assert db.execute("SHOW data_directory").fetchone()[0] == str(cluster)
                exercise(db)
        finally:
            run("pg_ctl", "-m", "fast", "-w", "stop")


if __name__ == "__main__":
    main()
