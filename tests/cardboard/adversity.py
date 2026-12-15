"""Exercise the same public window and real gateway in adverse conditions."""

import time

from playwright.sync_api import expect

from browser import FRAME, Student, operation
from database import counts, fingerprint, one, subject
from projects import identity, lookup, model, verify_project


def modified(a, point):
    a.click(a.cell(*point))
    a.unsaved()


def stale(pw, stack, folder):
    who = "twosessions"
    name = "Courtyard"
    with Student(pw, stack, folder / "builder") as a, Student(pw, stack, folder / "other-window") as b:
        a.sign_in(who, True)
        a.launch()
        a.new(name)
        a.save()
        initial = lookup(a, name)
        b.sign_in(who)
        b.launch()
        b.open(name)
        modified(a, (2, 3))
        modified(b, (4, 5))
        a.save()
        current, n = verify_project(a, model(name, {0: {(2, 3)}}))
        assert n == 2
        with b.faults("project-save", "project-approve"):
            b.page.keyboard.press("Control+s")
            expect(b.l("save-status")).to_have_text("Unsaved")
            expect(b.l("copy")).to_be_visible()
            expect(b.l("reload")).to_be_visible()
            expect(b.cell(4, 5)).to_have_attribute("aria-pressed", "true")
            b.request("project-approve", identity(initial), status=409)
            b.shot("conflict")
        # The host must refuse to dismiss an unresolved conflict.
        b.click(b.win.get_by_role("button", name="Close", exact=True))
        b.choose("Cancel")
        expect(b.l("recovery")).to_be_visible()
        b.hit("copy")
        b.saved()
        copied, copy_n = verify_project(b, model(name + " copy", {0: {(4, 5)}}))
        assert copied["id"] != current["id"] and copy_n == 1
        b.hit("home")
        b.ready()
        b.open(name)
        modified(a, (6, 6))
        a.save()
        modified(b, (7, 8))
        with b.faults("project-save"):
            b.hit("home")
            b.choose("Save")
            expect(b.l("recovery")).to_be_visible()
        b.hit("reload")
        b.hit("confirm-yes")
        b.saved()
        expect(b.cell(6, 6)).to_have_attribute("aria-pressed", "true")
        expect(b.cell(7, 8)).to_have_attribute("aria-pressed", "false")
        assert verify_project(a, model(name, {0: {(2, 3), (6, 6)}}))[1] == 3
        a.close()
        b.close()


def interrupted(pw, stack, folder):
    who, name = "interrupted", "Terrace"
    with Student(pw, stack, folder) as a:
        a.sign_in(who, True)
        a.launch()
        a.new(name)
        a.save()
        p = a.page
        modified(a, (1, 2))

        def saves():
            return sum(op == "project-save" for op, _ in a.metrics["operations"])

        # Stop a real in-flight mutation at the same lock used by the Files writer.
        with stack.db() as lock:
            lock.execute("SELECT pg_advisory_xact_lock(4831,0)")
            p.keyboard.press("Control+s")
            expect(a.l("save-status")).to_have_text("Saving…")
            until = time.monotonic() + 9
            while time.monotonic() < until:
                if one(
                    lock,
                    "SELECT EXISTS(SELECT FROM pg_locks WHERE locktype='advisory' AND NOT granted AND classid=4831)",
                ):
                    break
                p.wait_for_timeout(40)
            else:
                raise AssertionError("Gateway save did not reach the PostgreSQL writer")
            a.click(a.cell(3, 4))
            expect(a.l("save-status")).to_have_text("Saving…")
            a.metrics["blockedWriterSawEdit"] = a.l("tile-total").inner_text()
            assert a.metrics["blockedWriterSawEdit"] == "2"
        a.unsaved()
        assert saves() == 2
        first, n = verify_project(a, model(name, {0: {(1, 2)}}))
        assert n == 2
        a.save()
        row, n = verify_project(a, model(name, {0: {(1, 2), (3, 4)}}))
        assert saves() == n == 3
        with stack.db() as db:
            assert db.execute(
                "SELECT x,y FROM webos_cardboard.cell WHERE item=%s AND ordinal=2", (row["id"],)
            ).fetchall() == [(1, 2)]
        # Drop the successful response between the packaged gateway and browser.
        pattern = "**/gateway/use"
        events = []

        def lose(route):
            op = operation(route.request)
            events.append(op)
            if op == "project-save":
                response = route.fetch()
                assert response.status == 200
                route.abort("connectionclosed")
            else:
                route.continue_()

        modified(a, (4, 4))
        with a.faults("project-save"):
            p.route(pattern, lose)
            a.save()
            p.unroute(pattern, lose)
        assert events == ["project-save", "project-open"], events
        row, n = verify_project(a, model(name, {0: {(1, 2), (3, 4), (4, 4)}}))
        assert n == 4
        a.metrics["lostAcknowledgement"] = events
        modified(a, (5, 4))
        # Lose the request before the server sees it. Reconciliation must precede retry.
        before = []

        def dropped(route):
            op = operation(route.request)
            before.append(op)
            if op == "project-save":
                route.abort("connectionfailed")
            else:
                route.continue_()

        with a.faults("project-save"):
            p.route(pattern, dropped)
            p.keyboard.press("Control+s")
            expect(a.l("recovery")).to_be_visible()
            expect(a.l("save-status")).to_have_text("Unsaved")
            p.unroute(pattern, dropped)
        assert before == ["project-save", "project-open"], before
        a.metrics["lostRequest"] = before
        assert lookup(a, name) == row
        a.hit("retry")
        a.saved()
        assert verify_project(a, model(name, {0: {(1, 2), (3, 4), (4, 4), (5, 4)}}))[1] == 5
        a.close()


def outages(pw, stack, folder):
    name, who = "Stack study", "outagestudent"
    with Student(pw, stack, folder) as a:
        a.sign_in(who, True)
        a.launch()
        a.new(name)
        a.save()
        p = a.page
        owner = subject(stack, who)
        initial = counts(stack, owner)
        baseline = fingerprint(stack)
        modified(a, (6, 1))
        # Reject growth at Files' actual home quota after the codec wrote its rows.
        with stack.db() as db:
            quota = one(db, "SELECT home_bytes FROM webos_files.tree_config")
            db.execute("UPDATE webos_files.tree_config SET home_bytes=1")
        try:
            with a.faults("project-save", "project-open"):
                a.hit("home")
                a.choose("Save")
                expect(a.l("recovery")).to_be_visible()
                a.unsaved()
                expect(a.cell(6, 1)).to_have_attribute("aria-pressed", "true")
                a.shot("quota")
                a.click(a.win.get_by_role("button", name="Close", exact=True))
                a.choose("Save")
                a.settled()
                a.ui.locator("#recovery:not([hidden])").wait_for()
                expect(a.l("save-status")).to_have_text("Unsaved")
                expect(p.locator(FRAME)).to_have_count(1)
        finally:
            with stack.db() as db:
                db.execute("UPDATE webos_files.tree_config SET home_bytes=%s", (quota,))
        assert counts(stack, owner) == initial and fingerprint(stack) == baseline
        # Confirm the real beforeunload guard and keep editing in this tab.
        dialogs = []

        def dismiss(dialog):
            dialogs.append(dialog.type)
            dialog.dismiss()

        p.once("dialog", dismiss)
        p.evaluate("()=>{setTimeout(()=>window.location.reload(),10)}")
        p.wait_for_timeout(500)
        assert dialogs == ["beforeunload"], dialogs
        expect(a.cell(6, 1)).to_have_attribute("aria-pressed", "true")
        a.hit("retry")
        a.saved()
        initial, n = verify_project(a, model(name, {0: {(6, 1)}}))
        assert n == 2
        # A marker proves execution reached revision insertion *after* cells.
        before = fingerprint(stack)
        with stack.db() as db:
            db.execute("""CREATE FUNCTION public.qa_interrupt_accepted() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                  IF NEW.codec='cardboard/1' AND EXISTS (
                     SELECT FROM webos_cardboard.cell WHERE (subject,item,ordinal)=(NEW.subject,NEW.id,NEW.ordinal))
                  THEN RAISE EXCEPTION 'QA stop after geometry' USING ERRCODE='22023'; END IF;
                  RETURN NEW;
                END $$""")
            db.execute("""CREATE TRIGGER qa_interrupt BEFORE INSERT ON webos_files.revision
                          FOR EACH ROW EXECUTE FUNCTION public.qa_interrupt_accepted()""")
        modified(a, (6, 2))
        try:
            with a.faults("project-save", "project-open"):
                p.keyboard.press("Control+s")
                expect(a.l("recovery")).to_be_visible()
                a.unsaved()
                expect(a.cell(6, 2)).to_have_attribute("aria-pressed", "true")
        finally:
            with stack.db() as db:
                db.execute("DROP TRIGGER qa_interrupt ON webos_files.revision")
                db.execute("DROP FUNCTION public.qa_interrupt_accepted()")
        assert before == fingerprint(stack) and lookup(a, name) == initial
        assert "QA stop after geometry" in (stack.root / "postgres.log").read_text()
        a.hit("retry")
        a.saved()
        initial, n = verify_project(a, model(name, {0: {(6, 1), (6, 2)}}))
        assert n == 3
        modified(a, (6, 3))
        # Stop the cluster beneath the signed-in browser, including its admission DB.
        with a.faults(
            "project-save",
            "project-open",
            "/gateway/challenge",
            "/gateway/authorize",
            "/api/v1/desktop-status",
            "/gateway/use",
            "/authorize",
            "/gateway/session",
        ):
            stack.stop_db()
            try:
                p.keyboard.press("Control+s")
                expect(a.l("recovery")).to_be_visible(timeout=18000)
                a.unsaved()
                expect(a.cell(6, 3)).to_have_attribute("aria-pressed", "true")
                a.shot("database-offline")
            finally:
                stack.start_db()
        assert lookup(a, name) == initial
        a.hit("retry")
        a.saved()
        assert verify_project(a, model(name, {0: {(6, 1), (6, 2), (6, 3)}}))[1] == 4
        a.metrics.update(
            dismissedReload=dialogs, quotaRollback=True, interruptedTransaction=True, databaseRestart=True
        )
        modified(a, (6, 4))
        a.click(a.win.get_by_role("button", name="Close", exact=True))
        a.choose("Save", "save-before-close")
        expect(p.locator(FRAME)).to_have_count(0)
        assert verify_project(a, model(name, {0: {(6, 1), (6, 2), (6, 3), (6, 4)}}))[1] == 5
        a.launch()
        a.open(name)
        modified(a, (6, 5))
        a.click(a.button("Session: " + a.who))
        a.click(a.button("Sign out"))
        a.choose("Save", "save-at-signout")
        a.button("Session: Anon").wait_for()
        expect(p.locator(FRAME)).to_have_count(0)
        a.sign_in(who, load=False)
        a.launch()
        a.open(name)
        assert verify_project(a, model(name, {0: {(6, y) for y in range(1, 6)}}))[1] == 6
        a.close()
