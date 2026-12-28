"""Independent probes against only the synthetic cluster created by Stack."""

import json
from contextlib import contextmanager
from hashlib import sha256
from uuid import uuid4

import psycopg

from browser import write_result
from projects import (
    canonical,
    digest,
    identity,
    model,
    save_fields,
    verify_project,
)


def one(db, query, *params):
    (row,) = db.execute(query, params).fetchall()
    (value,) = row
    return value


def subject(stack, name):
    with stack.db() as db:
        return one(db, "SELECT subject FROM webos_identity.account WHERE username=%s", name)


def credentials(stack, name):
    with stack.db() as db:
        (args,) = db.execute(
            """SELECT s.subject,s.sid::text,s.key_x,s.key_y,t.epoch::text,p.epoch::text
          FROM webos_identity.account a JOIN webos_identity.registered_session s USING(subject)
          CROSS JOIN webos_files.tree_authority t CROSS JOIN webos_files.admission_authority p
          WHERE a.username=%s AND NOT a.disabled AND s.deadline>extract(epoch FROM clock_timestamp())
          ORDER BY s.deadline DESC LIMIT 1""",
            (name,),
        ).fetchall()
    return args


@contextmanager
def runtime(stack, name, principal=None):
    principal = principal or credentials(stack, name)
    with stack.db("cb_files") as db:
        assert db.execute("""SELECT current_user,rolsuper,rolbypassrls,rolcreaterole
                           FROM pg_roles WHERE rolname=current_user""").fetchone() == (
            "cb_files",
            False,
            False,
            False,
        )
        for key, value in zip(
            ("subject", "session", "key_x", "key_y", "tree_epoch", "admission_epoch"), principal, strict=True
        ):
            one(db, "SELECT set_config(%s,%s,true)", "webos_files." + key, value)
        yield db


def sql_denied(db, expected, query, *args):
    try:
        with db.transaction():
            db.execute(query, args)
    except psycopg.Error as err:
        assert err.sqlstate in ([expected] if isinstance(expected, str) else expected), (
            query,
            err.sqlstate,
            str(err),
        )
        return err.sqlstate
    raise AssertionError("Unexpected success: " + query)


def counts(stack, person):
    with stack.db() as db:
        return {
            name: one(db, "SELECT count(*) FROM " + name + " WHERE subject=%s", person)
            for name in [
                "webos_cardboard.design",
                "webos_cardboard.cell",
                "webos_cardboard.approval",
                "webos_cardboard.archived",
                "webos_files.app_project",
                "webos_files.revision",
                "webos_files.item",
                "webos_files.location",
            ]
        }


def fingerprint(stack):
    """Evidence for restart, independent restore and rollback without printing private session keys."""
    with stack.db() as db:
        return {
            table: sha256(
                json.dumps(
                    db.execute(
                        "SELECT * FROM webos_cardboard."
                        + table
                        + " ORDER BY 1,2"
                        + ("" if table == "archived" else ",3")
                        + (",4,5,6" if table == "cell" else "")
                    ).fetchall(),
                    default=str,
                ).encode()
            ).hexdigest()
            for table in ("design", "cell", "approval", "archived")
        }


def create_team(owner, peer):
    """Enroll a real manager and worker using the signed, team-capable Records app."""
    stack, team = owner.stack, str(uuid4())
    worker = subject(stack, peer.who)

    def records(action, **fields):
        return owner.request(action, fields, resource="records")

    assert records("team-create", business=team, name="Architecture 101")["business"] == team
    state = records("team-member", business=team, worker=worker, active=True)
    if state["invited"]:
        who, sid, *_ = credentials(stack, peer.who)
        with stack.db() as db:
            invitation = one(
                db, "SELECT id FROM webos_business.invitation WHERE recipient=%s AND business=%s", who, team
            )
        with stack.db("cb_management") as db:
            one(
                db,
                "SELECT webos_business.change(%s,%s,%s,%s,%s)",
                who,
                sid,
                team,
                uuid4(),
                json.dumps(dict(action="answer", invitation=str(invitation), accept=True)),
            )
    else:
        assert state["active"]
    with stack.db() as db:
        members = db.execute(
            "SELECT subject,role FROM webos_teams.member WHERE business=%s", (team,)
        ).fetchall()
        assert set(members) == {(subject(stack, owner.who), "manager"), (worker, "worker")}, members
    return team


def storage_proof(a, b, team, doc, row):
    s, item, rev = a.stack, row["id"], row["acceptedRevision"]
    owner, peer = subject(s, a.who), subject(s, b.who)
    denied = {}
    with runtime(s, a.who) as db:
        for table in ("design", "cell", "approval", "archived"):
            denied[table] = sql_denied(db, "42501", "SELECT * FROM webos_cardboard." + table)
        for name in ("read_v1", "write_v1", "retire", "active_owner", "save_active", "shelf"):
            assert not one(
                db,
                "SELECT has_function_privilege(current_user, %s::regproc, 'EXECUTE')",
                "webos_cardboard." + name,
            )
        denied["purge"] = sql_denied(db, "42501", "SELECT webos_credit.purge_retired_files(%s)", owner)
        denied["team"] = sql_denied(
            db,
            "42501",
            """SELECT webos_teams.share_app_document(
            'cardboard-studio',%s,%s,%s,%s,'read')""",
            team,
            item,
            rev,
            peer,
        )
        denied["binding"] = sql_denied(
            db,
            "42501",
            """SELECT webos_teams.bind_app_project(
            %s,%s,%s,'cardboard/1')""",
            team,
            item,
            rev,
        )
        denied["exchange"] = sql_denied(
            db,
            "42501",
            """SELECT webos_exchange.catalog_reference(
            'cardboard/1',%s,%s,%s)""",
            owner,
            item,
            rev,
        )
        denied["wrong hash"] = sql_denied(
            db, "22023", "SELECT webos_cardboard.approve(%s,%s,%s)", item, rev, "0" * 64
        )
        editions = db.execute("SELECT * FROM webos_cardboard.history(%s,NULL)", (item,)).fetchall()
        assert editions[0][1] == rev
        for version in ("draft", "approved", "history"):
            n, token, canonical_hash, raw = db.execute(
                "SELECT * FROM webos_cardboard.edition(%s,%s,%s)", (item, rev, version)
            ).fetchone()
            assert token == rev and n == editions[0][0] and canonical_hash == digest(doc)
            assert json.loads(raw) == doc and sha256(raw).hexdigest() == row["sha256"] != canonical_hash
        assert len(db.execute("SELECT * FROM webos_cardboard.list_projects(NULL)").fetchall()) >= 1
        before = counts(s, owner)
        invalid = [
            {**doc, "layers": {"0": [[0, 0], [0, 0]]}},
            {**doc, "layers": {"1": [[doc["width_cells"], 1]]}},
            {**doc, "layers": {"102": [[0, 0]]}},
            {**doc, "layers": {"-1": [[0, 0]]}},
            {**doc, "layers": {"01": [[0, 0]]}},
            {**doc, "layers": {"0": [[False, True]]}},
            {**doc, "width_cells": 50},
            {**doc, "thickness_um": 0},
            {**doc, "layers": {"0": [[5, 3], [1, 2]]}},
            {**doc, "owner": owner},
        ]
        for i, invalid_doc in enumerate(invalid):
            denied["shape" + str(i)] = sql_denied(
                db,
                "22023",
                "SELECT * FROM webos_cardboard.save_project(%s,%s,NULL,%s)",
                uuid4(),
                doc["name"],
                canonical(invalid_doc),
            )
        denied["title"] = sql_denied(
            db,
            "22023",
            "SELECT * FROM webos_cardboard.save_project(%s,%s,NULL,%s)",
            uuid4(),
            "Incorrect title",
            canonical(doc),
        )
    assert counts(s, owner) == before
    with runtime(s, b.who) as db:
        assert not db.execute("SELECT * FROM webos_cardboard.list_projects(NULL)").fetchall()
        for name, q, args in [
            ("open", "open_project(%s,%s)", (item, rev)),
            ("history", "history(%s,NULL)", (item,)),
            ("edition", "edition(%s,%s,'approved')", (item, rev)),
            ("approve", "approve(%s,%s,%s)", (item, rev, digest(doc))),
            ("save", "save_project(%s,%s,%s,%s)", (item, doc["name"], rev, canonical(doc))),
            ("archive", "set_archived(%s,%s,true)", (item, rev)),
            ("restore", "set_archived(%s,%s,false)", (item, rev)),
        ]:
            denied["peer " + name] = sql_denied(db, "WF404", "SELECT * FROM webos_cardboard." + q, *args)
    with s.db() as db:
        assert not one(db, "SELECT EXISTS(SELECT FROM webos_files.content WHERE digest=%s)", row["sha256"])
        assert not one(db, "SELECT EXISTS(SELECT FROM webos_files.location WHERE id=%s)", item)
        for table in ("webos_teams.project", "webos_teams.working_copy", "webos_exchange.file_revision"):
            assert not one(db, "SELECT EXISTS(SELECT FROM " + table + " WHERE item=%s)", item)
        assert not one(
            db, "SELECT EXISTS(SELECT FROM webos_teams.document_format WHERE kind='cardboard-studio')"
        )
        assert one(db, "SELECT count(*) FROM webos_teams.document_format WHERE kind='records'") == 1
    return dict(
        role="cb_files", members=2, denied=denied, approved=digest(doc), receipt=row["sha256"], before=before
    )


def retirement(pw, stack, folder):
    """Activate renewal only inside the empty, synthetic treasury after other scenarios."""
    from browser import Student

    name = "retirestudent"
    with Student(pw, stack, folder / "account") as a:
        a.sign_in(name, True)
        a.launch()
        a.new("Design to retire")
        a.save()
        a.click(a.cell(2, 3))
        a.prepare()
        a.hit("approve")
        a.settled()
        a.close()
        doc = model("Design to retire", {0: {(2, 3)}})
        row, n = verify_project(a, doc, approved=True)
        assert n == 2
        a.request("project-archive", identity(row))
        active = model("Keep for recovery", {1: {(5, 6)}})
        other = a.request("project-save", save_fields(active))
        a.request("project-approve", identity(other))
        live = credentials(stack, name)
        target = live[0]
    prior = counts(stack, target)
    assert prior["webos_cardboard.archived"] == 1 and prior["webos_cardboard.approval"] == 2

    with stack.db() as db:
        assert one(
            db,
            "SELECT NOT EXISTS(TABLE webos_ledger.treasury) AND current_database() LIKE 'cardboard_qualification%%'",
        )
        db.execute(
            "INSERT INTO webos_ledger.treasury SELECT 1, subject FROM webos_identity.account WHERE username='cboperator'"
        )
        db.execute("INSERT INTO webos_ledger.wallet VALUES('treasury',NULL,'treasury')")
        number = one(
            db,
            """INSERT INTO webos_ledger.operations(reference,kind,amount,description,status,created_at,finished_at)
                         VALUES('treasury:issuance','issue',9000000000000000000,'Synthetic treasury','posted',1,1)
                         RETURNING seq""",
        )
        db.execute(
            "INSERT INTO webos_ledger.movements(operation,destination,amount) VALUES(%s,'treasury',9000000000000000000)",
            (number,),
        )
    stack.command(
        "psql",
        "-qX",
        "-v",
        "ON_ERROR_STOP=1",
        "-f",
        stack.backend / "migrations/postgres/enable_credit_renewal.psql",
    )
    with stack.db() as db:
        one(db, "SELECT webos_ledger.signup_credit(%s)", target)
        charge = str(uuid4())
        one(db, "SELECT webos_ledger.reserve_charge(%s,%s,9801,'Synthetic prior service')", charge, target)
        one(db, "SELECT webos_ledger.finish_charge(%s,%s,'posted')", charge, target)
        due = one(
            db,
            """UPDATE webos_credit.account_lifetime SET paid_through=floor(extract(epoch FROM clock_timestamp()))-60
                        WHERE subject=%s RETURNING paid_through""",
            target,
        )
        db.execute("INSERT INTO webos_management.am_retained VALUES(%s)", (target,))
        offer = uuid4()
        db.execute(
            "INSERT INTO webos_credit.intro_offer SELECT %s,2,1,subject FROM webos_identity.account WHERE username='cboperator'",
            (offer,),
        )
        db.execute("INSERT INTO webos_credit.current_intro_offer VALUES(true,%s)", (offer,))

    def decide():
        with stack.db("cb_renewal") as db:
            return one(db, "SELECT webos_credit.process_due(%s,%s)", target, due)

    assert decide() == "skipped"
    with stack.db("cb_renewal") as db:
        sql_denied(db, "42501", "SELECT webos_credit.purge_retired_files(%s)", target)
    assert counts(stack, target) == prior
    with stack.db() as db:
        db.execute("DELETE FROM webos_management.am_retained WHERE subject=%s", (target,))
    assert decide() == "recovering" and counts(stack, target) == prior
    # Recovery still allows read and export of active designs but cannot
    # change a draft, create a new study or restore an archived one.
    with runtime(stack, name, live) as db:
        assert one(db, "SELECT count(*) FROM webos_cardboard.list_archived(NULL)") == 1
        assert one(db, "SELECT count(*) FROM webos_cardboard.list_projects(NULL)") == 1
        approved = one(
            db,
            "SELECT body FROM webos_cardboard.edition(%s,%s,'approved')",
            other["id"],
            other["acceptedRevision"],
        )
        assert json.loads(approved) == active
        sql_denied(
            db,
            "42501",
            "SELECT webos_cardboard.approve(%s,%s,%s)",
            other["id"],
            other["acceptedRevision"],
            digest(active),
        )
        sql_denied(
            db, "42501", "SELECT webos_cardboard.set_archived(%s,%s,false)", row["id"], row["acceptedRevision"]
        )
        sql_denied(
            db,
            "42501",
            "SELECT * FROM webos_cardboard.save_project(%s,%s,NULL,%s)",
            uuid4(),
            doc["name"],
            canonical(doc),
        )
    with stack.db() as db:
        assert one(db, "SELECT webos_credit.recovery_status(%s)", target) == "recovering"
        db.execute("UPDATE webos_credit.recovery_window SET expires=due+1 WHERE subject=%s", (target,))
        assert one(db, "SELECT webos_credit.recovery_status(%s)", target) == "expired"
    assert decide() == "retiring" and decide() == "skipped"
    with runtime(stack, name, live) as db:
        sql_denied(db, "42501", "SELECT * FROM webos_cardboard.list_projects(NULL)")
    with stack.db("cb_renewal") as db:
        assert one(db, "SELECT webos_credit.finalize_retirement(%s)", target) == "pending"
        swept = one(db, "SELECT webos_credit.purge_retired_files(%s)", target)
        assert swept["deferred"] == swept["preserved"] == 0 and swept["removed"] >= 1
        one(db, "SELECT webos_chat.retire_account(%s)", target)
    with stack.db("cb_mail") as db:
        one(db, "SELECT webos_mail.finish_retirement(%s)", target)
    with stack.db("cb_renewal") as db:
        assert one(db, "SELECT webos_credit.finalize_retirement(%s)", target) == "finalized"
    with stack.db() as db:
        assert not one(db, "SELECT EXISTS(SELECT FROM webos_identity.account WHERE subject=%s)", target)
        assert one(
            db, "SELECT EXISTS(SELECT FROM webos_management.retirement_complete WHERE subject=%s)", target
        )
    after = counts(stack, target)
    assert not any(after.values()), after
    write_result(
        folder / "retirement.json",
        dict(
            before=prior,
            after=after,
            cleanup=swept,
            states=["retained", "recovering", "expired", "retiring", "pending", "finalized"],
        ),
    )


def pagination(pw, stack, folder):
    """An archived first page must not hide the only current project or its oldest revision."""
    from playwright.sync_api import expect

    from browser import Student

    with Student(pw, stack, folder) as a:
        a.sign_in("architecturalarchive", True)
        ids = sorted(uuid4() for _ in range(67))
        save = "SELECT revision FROM webos_cardboard.save_project(%s,%s,%s,%s)"
        with runtime(stack, a.who) as db:
            for i, key in enumerate(ids[:-1]):
                doc = model(f"Stored study {i + 1}", {0: {(1, 1)}})
                rev = one(db, save, key, doc["name"], None, canonical(doc))
                one(db, "SELECT webos_cardboard.set_archived(%s,%s,true)", key, rev)
            rev = None
            for i in range(66):
                doc = model(f"Topography {i + 1}", {i: {(3, 4)}})
                rev = one(db, save, ids[-1], doc["name"], rev, canonical(doc))
        active = a.request("project-list", dict(after=None))
        assert active["next"] is None and [e["id"] for e in active["projects"]] == [str(ids[-1])]
        first = a.request("archived-list", dict(after=None))
        second = a.request("archived-list", dict(after=first["next"]))
        assert len(first["projects"]) == 64 and second["next"] is None
        assert [e["id"] for e in first["projects"] + second["projects"]] == list(map(str, ids[:-1]))
        a.launch()
        expect(a.l("projects").locator(".card")).to_have_count(1)
        a.hit("archive")
        a.settled()
        expect(a.l("projects").locator(".card")).to_have_count(64)
        a.hit("more")
        a.settled()
        expect(a.l("projects").locator(".card")).to_have_count(66)
        expect(a.l("more")).to_be_hidden()
        a.click(a.l("projects").get_by_text("Stored study 66", exact=True))
        a.settled()
        a.hit("archive")
        a.ready()
        expect(a.l("projects").locator(".card")).to_have_count(2)
        a.open("Topography 66")
        a.tab("make")
        a.hit("history")
        expect(a.l("edits").locator("button")).to_have_count(64)
        a.hit("older")
        a.settled()
        expect(a.l("edits").locator("button")).to_have_count(66)
        expect(a.l("older")).to_be_hidden()
        labels = a.l("edits").locator("strong").all_inner_texts()
        assert labels == [
            ("Draft" if n == 66 else "Saved") + f" r{n} · Topography {n}" for n in range(66, 0, -1)
        ]
        a.click(a.l("edits").get_by_text("Saved r1 · Topography 1", exact=True))
        a.settled()
        expect(a.l("edition-name")).to_have_text("Saved · r1")
        a.shot("earliest")
        a.metrics["pagination"] = {
            "archived": [64, 2],
            "activeAfterRestore": 2,
            "history": [64, 2],
            "selected": labels[-1],
        }
        a.close()

        # Restore the remaining archive to put the default title on page two.
        # A name suggestion may read the index but must not open any document.
        with runtime(stack, a.who) as db:
            for key in ids[:-2]:
                one(db, "SELECT webos_cardboard.set_archived(%s,%s,false)", key, f"{key}.1")
            doc = model("Untitled study", {0: {(0, 0)}})
            one(db, save, ids[-1], doc["name"], rev, canonical(doc))
        a.launch()
        expect(a.l("projects").locator(".card")).to_have_count(64)
        expect(a.l("more")).to_be_visible()
        expect(a.l("projects").get_by_text("Untitled study", exact=True)).to_have_count(0)
        opens = sum(op == "project-open" for op, _ in a.metrics["operations"])
        a.hit("new")
        expect(a.l("name")).to_have_value("Untitled study 2")
        assert sum(op == "project-open" for op, _ in a.metrics["operations"]) == opens
        a.page.keyboard.press("Escape")
        expect(a.l("settings")).to_be_hidden()
        a.metrics["nextBlankTitle"] = "Untitled study 2"
        a.close()
