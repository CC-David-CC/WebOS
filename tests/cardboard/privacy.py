"""Cross-account access, archive, team membership, release and sign-out checks."""

from uuid import uuid4

from playwright.sync_api import expect

from browser import Student, write_result
from database import (
    counts,
    create_team,
    credentials,
    runtime,
    sql_denied,
    storage_proof,
    subject,
)
from projects import (
    digest,
    identity,
    lookup,
    model,
    rectangle,
    save_fields,
    verify_project,
)


def attempts(student, item):
    edition = dict(item, version="approved")
    layout = dict(edition, bed="24x36", scores=[])
    checks = [
        ("project-open", item),
        ("project-open", dict(item, expectedRevision=None)),
        ("project-history", dict(item, expectedRevision=None)),
        ("project-history", item),
        ("project-review", item),
        ("project-approve", item),
        ("project-save", dict(save_fields(model("Another student", {0: {(2, 3)}})), **item)),
        ("project-archive", item),
        ("project-restore", item),
        ("project-layout", layout),
        ("project-preview", edition),
        ("project-preview", dict(item, version="draft")),
        ("project-preview", dict(item, version="history")),
    ]
    checks.extend(("project-export", dict(edition, format=f)) for f in ("manifest", "pdf"))
    checks.extend(
        [
            ("project-export", dict(layout, format="ai", sheet=1)),
            ("project-export", dict(layout, format="zip")),
            ("project-export", dict(layout, version="draft", format="zip")),
            ("project-export", dict(layout, version="history", format="ai", sheet=1)),
        ]
    )
    with student.faults(*(op for op, _ in checks)):
        return [
            (op, student.request(op, args, op in ("project-preview", "project-export"), 404))
            for op, args in checks
        ]


def direct(pw, stack, folder):
    who, peer = "managerone", "workertwo"
    with Student(pw, stack, folder / "owner") as a, Student(pw, stack, folder / "worker") as b:
        a.sign_in(who, True)
        b.sign_in(peer, True)
        a.launch()
        b.launch()
        team = create_team(a, b)
        print("Same business", flush=True)
        doc = model("Private courtyard " + uuid4().hex[:8], {0: rectangle(1, 2, 7, 9), 2: {(0, 1), (3, 5)}})
        fields = save_fields(doc)
        first = a.request("project-save", fields)
        assert a.request("project-save", fields) == first
        assert a.request("project-save", save_fields(doc, first)) == first
        doc["name"] += " · façade"
        row = a.request("project-save", save_fields(doc, first))
        item = identity(row)
        review = a.request("project-approve", item)
        assert review["approvedDigest"] == digest(doc)
        assert (row, 2) == verify_project(a, doc, approved=True)
        report = storage_proof(a, b, team, doc, row)
        report["sharingPathsDenied"] = sharing_paths(a, b, team, row)
        print("Direct SQL", flush=True)
        actual = attempts(b, item)
        missing = str(uuid4())
        absent = attempts(b, dict(project=missing, expectedRevision=missing + ".2"))
        assert actual == absent, (actual, absent)
        report.update(deniedSigned=len(actual), sameResponseAsMissing=True)
        assert not b.request("project-list", {"after": None})["projects"]
        assert not b.request("archived-list", {"after": None})["projects"]
        write_result(folder / "privacy.json", report)
        a.close()
        b.close()


def sharing_paths(a, b, team, row):
    peer, item, token = subject(a.stack, b.who), row["id"], row["acceptedRevision"]
    share = dict(business=team, item=item, revision=token, worker=peer, permission="edit")
    offer = dict(
        requestId=str(uuid4()),
        recipient=peer,
        label="Unavailable",
        project=item,
        revision=token,
        originals=["att12345678901234/example.pdf"],
    )
    denied = [
        ("team-app-share", share),
        ("team-app-grants", dict(business=team, item=item)),
        ("team-app-copy", dict(item=item)),
        ("team-list", {}),
        ("offer-project-originals", offer),
        ("project-copy", identity(row)),
        ("catalog", {}),
        ("share", identity(row)),
        ("project-approve", dict(identity(row), document={})),
        ("project-open", dict(identity(row), owner=peer)),
        ("project-list", dict(after=None, subject=peer)),
        ("studies", dict(project=item)),
        ("publish", identity(row)),
    ]
    with a.faults(*(op for op, _ in denied), "project-originals"):
        for op, fields in denied:
            a.request(op, fields, status=403)
        for op, fields in [
            ("team-app-share", share),
            ("offer-project-originals", offer),
            ("project-originals", dict(project=item, revision=token, after=None)),
        ]:
            a.request(op, fields, status=404, resource="records")
    # The platform's sharing-capable app is still enabled and can list the team.
    records = b.request("team-list", resource="records")
    assert records["businesses"][0]["id"] == team and not records["projects"]
    assert not a.request("project-list", {"after": None}, resource="records")["projects"]
    return len(denied) + 3


def check_guest(a):
    item = a.cad()
    expect(item).to_have_count(0)
    a.shot("guest-cad")
    a.page.keyboard.press("Escape")
    if a.page.get_by_role("menuitem", name="CAD", exact=True).is_visible():
        a.page.mouse.click(270, 330)
    assert a.page.locator('iframe[title="Cardboard Studio"]').count() == 0
    assert a.page.evaluate("()=>!signedInSubject()")
    assert not a.page.evaluate("()=>serverFilesAvailable() && !!signedInSubject()")
    # The guest cannot access the signed authority. A direct unauthenticated
    # HTTP call must also be denied before data or a preview can be returned.
    for op in (
        "studies",
        "project-list",
        "archived-list",
        "project-open",
        "project-save",
        "project-approve",
        "project-review",
        "project-history",
        "project-preview",
        "project-layout",
        "project-export",
        "project-archive",
        "project-restore",
    ):
        reply = a.context.request.post(
            a.origin + "/gateway/use",
            data=dict(resource="cardboard-studio", operation=op),
            headers={"Origin": a.origin},
        )
        assert reply.status in (400, 401, 403) and "projects" not in reply.text()
    a.metrics["anonymousDenied"] = 13


def legacy(a, row):
    key = row["id"].replace("-", "")
    responses = {}
    for path in (
        "/catalog",
        "/api/catalog",
        "/api/catalog?limit=6",
        f"/api/catalog/{key}/preview.png",
        f"/api/catalog/{key}/copy",
        "/api/auth/me",
        "/api/auth/login",
        "/api/projects",
        "/api/projects/" + key,
        "/projects/" + key,
    ):
        headers = {"If-None-Match": '"' + row["sha256"] + '"', "Origin": a.origin}
        if path.endswith(("/copy", "/login")):
            r = a.context.request.post(a.origin + path, headers=headers, data={"id": key})
        else:
            r = a.context.request.get(a.origin + path, headers=headers)
        assert r.status in (404, 405), (path, r.status)
        assert row["title"].encode() not in r.body()
        responses[path] = r.status
    return responses


def lifecycle(pw, stack, folder):
    who, peer = "privatestudent", "nextstudent"
    with Student(pw, stack, folder) as a:
        a.home()
        check_guest(a)
        a.sign_in(who, True, load=False)
        a.launch("signed-cad")
        studies = a.request("studies")["studies"]
        assert len(studies) == 3
        copies = []
        for study in studies:
            doc = study["document"]
            a.library()
            a.click(a.l("extra-studies").locator("summary"))
            a.click(a.l("studies").get_by_role("button", name="Edit a copy of " + doc["name"], exact=True))
            expect(a.l("project-title")).to_have_text(doc["name"])
            a.unsaved()
            a.save()
            row, n = verify_project(a, doc)
            assert n == 1
            assert not a.request("project-review", identity(row))["approvedRevision"]
            copies.append(row)
            a.hit("home")
            a.ready()
        assert len({x["id"] for x in copies}) == 3
        a.new("Private atrium")
        a.click(a.cell(5, 5))
        a.prepare()
        a.hit("approve")
        a.settled()
        doc = model("Private atrium", {0: {(5, 5)}})
        row, n = verify_project(a, doc, approved=True)
        item = identity(row)
        a.hit("home")
        a.ready()
        expect(a.l("projects").locator("img")).to_have_count(4)
        a.click(a.ui.get_by_role("button", name="Archive Private atrium", exact=True))
        a.hit("confirm-yes")
        a.ready()
        expect(a.l("projects").locator(".card")).to_have_count(3)
        assert lookup(a, doc["name"], archived=True) == row
        with a.faults("project-open", "project-history", "project-preview", "project-export", "project-save"):
            a.request("project-open", item, status=404)
            a.request("project-history", dict(item, expectedRevision=None), status=404)
            a.request("project-preview", dict(item, version="approved"), True, 404)
            a.request("project-export", dict(item, version="approved", format="pdf"), True, 404)
            a.request("project-save", save_fields(doc, row), status=404)
        a.hit("archive")
        expect(a.l("shelf-title")).to_have_text("Archive")
        a.shot("archived")
        a.click(a.l("projects").get_by_text(doc["name"], exact=True))
        a.ready()
        assert verify_project(a, doc, approved=True) == (row, n)
        expect(a.l("projects").locator("img")).to_have_count(4)
        a.shot("restored")
        a.metrics["legacy"] = legacy(a, row)
        old = credentials(stack, who)
        a.sign_out()
        with runtime(stack, who, old) as db:
            sql_denied(db, "42501", "SELECT * FROM webos_cardboard.list_projects(NULL)")
        a.home("?design=" + row["id"].replace("-", "") + "&plans=1")
        a.sign_in(peer, True, load=False)
        a.launch()
        expect(a.l("projects").locator(".card")).to_have_count(0)
        assert not a.request("project-list", {"after": None})["projects"]
        assert a.request("studies")["studies"] == studies
        assert doc["name"] not in a.ui.locator("body").inner_text()
        assert not any(c["name"] == "studio_session" for c in a.context.cookies())
        assert not a.page.evaluate(
            """([id,title])=>[localStorage,sessionStorage].some(s=>
             Object.values(s).some(v=>v.includes(id)||v.includes(title)))""",
            [row["id"], row["title"]],
        )
        a.shot("new-account")
        a.close()


def authorization(pw, stack, folder):
    who = "accessstudent"
    with Student(pw, stack, folder) as a:
        a.sign_in(who, True)
        a.launch()
        a.new("Terraced garden")
        a.click(a.cell(4, 5))
        a.prepare()
        a.hit("approve")
        a.settled()
        row, n = verify_project(a, model("Terraced garden", {0: {(4, 5)}}), approved=True)
        assert n == 1
        a.tab("edit")
        item = identity(row)
        token = row["acceptedRevision"]
        fields = dict(item, version="approved", format="pdf")
        saved = a.request("project-export", fields, True)
        owner = subject(stack, who)
        cred = credentials(stack, who)
        allowed = counts(stack, owner)

        def revoke_checks():
            requests = [
                ("project-list", dict(after=None)),
                ("archived-list", dict(after=None)),
                ("studies", {}),
                ("project-open", item),
                ("project-review", item),
                ("project-history", dict(item, expectedRevision=None)),
                ("project-approve", item),
                ("project-preview", dict(item, version="draft")),
                ("project-export", fields),
                ("project-save", dict(save_fields(model("Changed", {})), **item)),
                ("project-archive", item),
                ("project-restore", item),
                ("project-layout", dict(item, version="approved", bed="24x36", scores=[])),
            ]
            with a.faults(*(op for op, _ in requests)):
                for op, args in requests:
                    a.request(op, args, op in ("project-preview", "project-export"), 403)
            assert counts(stack, owner) == allowed
            return len(requests)

        with stack.db() as db:
            db.execute("DELETE FROM webos_files.released_app WHERE app='cardboard-studio'")
        try:
            revoked = revoke_checks()
            with runtime(stack, who, cred) as db:
                sql_denied(db, "42501", "SELECT webos_cardboard.admit()")
        finally:
            with stack.db() as db:
                db.execute("INSERT INTO webos_files.released_app VALUES ('cardboard-studio')")
        assert a.request("project-export", fields, True) == saved
        with stack.db() as db:
            db.execute("INSERT INTO webos_files.command_only_account VALUES (%s)", (owner,))
        restricted = revoke_checks()
        with stack.db() as db:
            db.execute("INSERT INTO webos_files.app_preview VALUES ('cardboard-studio',%s)", (owner,))
        assert a.request("project-export", fields, True) == saved
        with stack.db() as db:
            db.execute(
                "DELETE FROM webos_files.app_preview WHERE app='cardboard-studio' AND subject=%s", (owner,)
            )
            db.execute("DELETE FROM webos_files.command_only_account WHERE subject=%s", (owner,))
            db.execute(
                "UPDATE webos_files.home_permission SET allowed=false WHERE subject=%s AND operation='read'",
                (owner,),
            )
        with a.faults("project-open", "project-export", "project-history"):
            for op, params in [
                ("project-open", item),
                ("project-history", dict(item, expectedRevision=None)),
                ("project-export", fields),
            ]:
                a.request(op, params, op == "project-export", 403)
        with stack.db() as db:
            db.execute(
                "UPDATE webos_files.home_permission SET allowed=true WHERE subject=%s AND operation='read'",
                (owner,),
            )
        assert a.request("project-export", fields, True) == saved
        a.click(a.cell(5, 5))
        a.unsaved()
        with stack.db() as db:
            db.execute("UPDATE webos_identity.registered_session SET deadline=1 WHERE subject=%s", (owner,))
        with runtime(stack, who, cred) as db:
            for expr, params in [
                ("list_projects(NULL)", ()),
                ("list_archived(NULL)", ()),
                ("admit()", ()),
                ("review(%s,%s)", (row["id"], token)),
                ("edition(%s,%s,'approved')", (row["id"], token)),
                ("open_project(%s,NULL)", (row["id"],)),
                ("history(%s,NULL)", (row["id"],)),
                ("set_archived(%s,%s,true)", (row["id"], token)),
                ("set_archived(%s,%s,false)", (row["id"], token)),
                ("approve(%s,%s,%s)", (row["id"], token, "0" * 64)),
            ]:
                sql_denied(db, "42501", "SELECT * FROM webos_cardboard." + expr, *params)
        with a.faults(
            "/gateway/challenge",
            "/api/v1/gateway/authorize",
            "/gateway/use",
            "/gateway/session",
            "project-save",
            "project-open",
            "project-export",
            "/api/v1/desktop-status",
        ):
            a.hit("save-button")
            expect(a.l("recovery")).to_be_visible(timeout=10000)
            a.unsaved()
            expect(a.cell(5, 5)).to_have_attribute("aria-pressed", "true")
            a.shot("expired-session")
            a.request("project-export", fields, True, (401, 403))
        assert counts(stack, owner) == allowed
        a.metrics.update(revoked=revoked, commandOnly=restricted, expiredRole=10, expiredDraftPreserved=True)
    with Student(pw, stack, folder / "new") as new:
        new.sign_in("differentowner", True)
        new.launch()
        expect(new.l("projects").locator(".card")).to_have_count(0)
        new.close()


def quick_close(pw, stack, folder):
    """An accepted window close must stop the shelf queue before a fast sign-out."""
    from browser import FRAME, operation

    who = "leavingshelf"
    with Student(pw, stack, folder) as a:
        a.sign_in(who, True)
        for i in range(5):
            doc = model(f"Model {i + 1}", {0: rectangle(i, 2, i + 2, 6)})
            a.request("project-save", save_fields(doc))
        p, held = a.page, []

        def retain(route):
            if operation(route.request) != "project-preview":
                route.continue_()
                return
            response = route.fetch()
            assert response.status == 200 and response.body().startswith(b"\x89PNG")
            held.append((route, response))

        pattern = "**/gateway/use"
        p.route(pattern, retain)
        a.launch()
        expect(a.l("projects").locator(".card")).to_have_count(5)
        for _ in range(200):
            if len(held) == 2:
                break
            p.wait_for_timeout(50)
        assert len(held) == 2
        a.click(a.win.get_by_role("button", name="Close", exact=True))
        expect(p.locator(FRAME)).to_have_attribute("inert", "", timeout=1200)
        for route, response in list(held):
            route.fulfill(response=response)
            response.dispose()
        expect(p.locator(FRAME)).to_have_count(0)
        assert len(held) == 2
        p.unroute(pattern, retain)
        a.sign_out()
        assert sum(op == "project-preview" and code == 200 for op, code in a.metrics["operations"]) == 2
        for _ in range(2):
            a.sign_in(who, load=False)
            a.launch()
            a.close()
            a.sign_out()
        a.metrics.update(previewsOnClose=2, remainingSuppressed=3, quickExits=2)


def late_preview(pw, stack, folder):
    """Hold an authentic response after authorization, then leave that account."""
    from browser import operation

    who = "latethumbnail"
    with Student(pw, stack, folder) as a:
        a.sign_in(who, True)
        a.launch()
        a.new("Only the first owner")
        a.click(a.cell(0, 0))
        a.save()
        held = []

        def retain(route):
            if operation(route.request) == "project-preview":
                response = route.fetch()
                assert response.status == 200 and response.body().startswith(b"\x89PNG")
                held.append((route, response))
            else:
                route.continue_()

        p = a.page
        pattern = "**/gateway/use"
        p.route(pattern, retain)
        a.hit("home")
        a.ready()
        for _ in range(150):
            if held:
                break
            p.wait_for_timeout(75)
        assert len(held) == 1
        expect(a.l("projects").locator("img")).to_have_count(0)
        # An old thumbnail completing after navigation must not be attached.
        a.new("Temporary draft")
        route, response = held.pop()
        route.fulfill(response=response)
        response.dispose()
        p.wait_for_timeout(200)
        expect(a.l("projects").locator(".card,img")).to_have_count(0)
        a.hit("home")
        a.choose("Discard")
        a.ready()
        for _ in range(150):
            if held:
                break
            p.wait_for_timeout(75)
        assert len(held) == 1
        with a.faults("project-preview"):
            a.sign_out()
            assert ["project-preview", "net::ERR_ABORTED"] in a.metrics["faults"]
            # Chromium has already cancelled the owner request. Complete
            # Playwright's held handler too, so the next context cannot
            # inherit a pending route when Python collects this one.
            stopped, response = held.pop()
            stopped.abort("aborted")
            response.dispose()
            p.unroute(pattern, retain)
        a.sign_in("lateclassmate", True, load=False)
        a.launch()
        p.wait_for_timeout(350)
        expect(a.l("projects").locator(".card,img")).to_have_count(0)
        assert "Only the first owner" not in a.ui.locator("body").inner_text()
        assert not a.request("project-list", {"after": None})["projects"]
        a.metrics.update(heldOwnerPNG=True, secondOwnerThumbnails=0)
        a.shot("after-late-response")
        a.close()
