"""Exercise two independent postmasters, a local application rollback and missing storage."""

from hashlib import sha256
from pathlib import Path

from playwright.sync_api import expect

from browser import Student, write_result
from database import counts, fingerprint, one, subject
from projects import (
    PAVILION,
    digest,
    identity,
    model,
    pavilion,
    save_fields,
    verify_project,
)


def release(path):
    return sha256((Path(path) / "viewer-release.json").read_bytes()).hexdigest()


def unavailable(pw, stack, folder):
    """Run on a cluster provisioned with install_app=False, never uninstall a schema."""
    with stack.db() as db:
        assert one(db, "SELECT to_regnamespace('webos_cardboard') IS NULL")
    with Student(pw, stack, folder) as a:
        a.sign_in("withoutdb", True)
        with a.faults("project-list", "studies", "project-save"):
            a.click(a.cad())
            expect(a.l("shelf-info")).to_contain_text("PostgreSQL project storage is unavailable")
            expect(a.l("new")).to_be_disabled()
            expect(a.l("starters")).to_be_hidden()
            a.click(a.l("shelf-info").get_by_role("button", name="Try again"))
            a.settled()
            expect(a.l("new")).to_be_disabled()
            a.shot("unavailable")
            a.request("project-save", save_fields(model("Unavailable", {})), status=503)
            a.request("studies", status=503)
            a.request("project-list", dict(after=None), status=503)
            a.close()
    with stack.db() as db:
        assert one(db, "SELECT to_regnamespace('webos_cardboard') IS NULL")
        assert one(db, "SELECT count(*) FROM webos_files.app_project WHERE codec='cardboard/1'") == 0


def restore_and_rollback(pw, stack, folder, previous_backend, previous_site):
    previous_backend, previous_site = Path(previous_backend).resolve(), Path(previous_site).resolve()
    folder = Path(folder)
    who = "resilience"
    report = {"selected": release(stack.site), "previous": release(previous_site)}
    assert report["previous"] != report["selected"]
    assert not (previous_backend / "webos_cardboard_backend").exists()
    assert b"cardboard-studio" not in (previous_site / "assets/desktop/apps.json").read_bytes()
    with Student(pw, stack, folder / "source") as a:
        a.sign_in(who, True)
        original = a.request("project-save", save_fields(pavilion()))
        approved = a.request("project-save", save_fields(pavilion(1), original))
        assert a.request("project-approve", identity(approved))["approvedDigest"] == digest(pavilion(1))
        draft = a.request("project-save", save_fields(pavilion(2), approved))
        archived = a.request("project-save", save_fields(model("On the shelf", {})))
        a.request("project-archive", identity(archived))
        assert verify_project(a, pavilion(2)) == (draft, 3)
        assert verify_project(a, pavilion(1), row=approved, approved=True) == (approved, 2)
        job = dict(identity(approved), format="zip", version="approved", bed="24x36", scores=[])
        first = a.request("project-export", job, True)
    expected = report["sourceRows"] = fingerprint(stack)
    person = subject(stack, who)
    report["sourceCounts"] = counts(stack, person)

    def reopen(active, stage):
        assert fingerprint(active) == expected
        with Student(pw, active, folder / stage) as a:
            a.sign_in(who)
            a.launch()
            a.open(PAVILION)
            assert verify_project(a, pavilion(2)) == (draft, 3)
            assert verify_project(a, pavilion(1), row=approved, approved=True) == (approved, 2)
            assert verify_project(a, pavilion(), row=original) == (original, 1)
            assert a.request("archived-list", dict(after=None))["projects"] == [archived]
            a.tab("make")
            a.hit("approved")
            a.settled()
            expect(a.l("edition-name")).to_have_text("Approved · r2")
            a.shot(stage)
            result = a.request("project-export", job, True)
            assert result == first
            report[stage] = {"rows": fingerprint(active), "approvedZip": result["sha256"]}
            a.close()
        assert fingerprint(active) == expected

    with stack.restored() as (other, details):
        report["restore"] = details
        reopen(other, "restored")
        # Add a valid private study to the copy only. It must never reach the source.
        with Student(pw, other, folder / "isolated") as b:
            b.sign_in(who)
            b.request("project-save", save_fields(model("Restored database only", {0: {(2, 2)}})))
            assert fingerprint(other) != expected
            assert fingerprint(stack) == expected
    assert counts(stack, person) == report["sourceCounts"]
    print("Independent restore and isolation passed", flush=True)
    stack.stop()
    try:
        stack.start(previous_backend, previous_site)
        with Student(pw, stack, folder / "rollback") as old:
            # The prior desktop probes the optional settings file by name.
            # Retain its exact expected 404 in the prior-release log only.
            with old.faults("version"):
                old.sign_in(who)
                expect(old.cad()).to_have_count(0)
                old.shot("previous-cad")
            for item in old.metrics["faults"]:
                if isinstance(item, list):
                    assert item == ["version", 404], item
            assert old.page.locator('iframe[title="Cardboard Studio"]').count() == 0
            assert fingerprint(stack) == expected
        report["rollback"] = dict(unchanged=fingerprint(stack), cardVisible=False)
    finally:
        stack.restart()
    reopen(stack, "returned")
    assert counts(stack, person) == report["sourceCounts"]
    write_result(folder / "recovery.json", report)
    return report
