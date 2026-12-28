"""Manual-only WebOS behavior. Time is neither simulated nor accelerated."""

import time

from playwright.sync_api import expect

from browser import FRAME, Student, midpoint
from database import counts, subject
from projects import model, verify_project


def prompt(a, action, decision, shot=None):
    if action == "close":
        a.click(a.win.get_by_role("button", name="Close", exact=True))
    elif action == "sign-out":
        a.click(a.button("Session: " + a.who))
        a.click(a.button("Sign out"))
    elif action == "make":
        a.click(a.ui.locator("button[data-page=make]"))
    else:
        a.hit(action)
    a.choose(decision, shot)


def saves(pw, stack, folder):
    name, who = "Model by hand", "manuallab"
    with Student(pw, stack, folder) as a:
        a.sign_in(who, True)
        owner = subject(stack, who)
        a.launch()

        def revisions():
            return counts(stack, owner)["webos_cardboard.design"]

        assert revisions() == 0
        a.new(name)
        a.click(a.cell(3, 1))
        a.hit("undo")
        a.hit("redo")
        a.click(a.cell(6, 3))
        a.unsaved()
        a.tab("explore")
        a.rendered()
        a.hit("exit")
        a.unsaved()
        a.shot("unsaved")
        assert not a.l("countdown").count()
        start = time.monotonic()
        a.page.wait_for_timeout(32500)
        seconds = time.monotonic() - start
        assert seconds >= 32 and revisions() == 0
        a.unsaved()
        prompt(a, "make", "Cancel", "before-preview")
        a.unsaved()
        prompt(a, "home", "Cancel", "before-shelf")
        a.unsaved()
        assert not any(op == "project-save" for op, _ in a.metrics["operations"])
        a.save()
        current = model(name, {0: {(3, 1), (6, 3)}})
        row, n = verify_project(a, current)
        assert n == 1 and revisions() == 1
        a.shot("saved")
        a.click(a.cell(0, 0))
        a.unsaved()
        a.click(a.cell(0, 0))
        a.saved()
        a.hit("configure")
        a.hit("create")
        a.saved()
        assert sum(op == "project-save" for op, _ in a.metrics["operations"]) == 1
        # A real shortcut during a captured stroke may never save half its geometry.
        p = a.page
        p.mouse.move(*midpoint(a.cell(1, 5)))
        p.mouse.down()
        p.mouse.move(*midpoint(a.cell(4, 5)), steps=4)
        p.keyboard.press("Control+s")
        p.wait_for_timeout(300)
        assert revisions() == 1
        p.mouse.up()
        a.unsaved()
        a.hit("undo")
        a.saved()
        a.hit("redo")
        a.unsaved()
        a.click(a.cell(6, 3))
        p.keyboard.press("Control+s")
        a.saved()
        current = model(name, {0: {(3, 1), (1, 5), (2, 5), (3, 5), (4, 5)}})
        assert verify_project(a, current)[1] == 2
        # The second idle period used to trigger the background save.
        a.click(a.cell(7, 2))
        a.unsaved()
        start = time.monotonic()
        p.wait_for_timeout(32000)
        elapsed = time.monotonic() - start
        assert elapsed >= 32 and revisions() == 2
        assert sum(op == "project-save" for op, _ in a.metrics["operations"]) == 2
        a.unsaved()
        prompt(a, "close", "Cancel", "before-close")
        a.unsaved()
        expect(a.cell(7, 2)).to_have_attribute("aria-pressed", "true")
        prompt(a, "home", "Discard")
        a.ready()
        a.open(name)
        expect(a.cell(7, 2)).to_have_attribute("aria-pressed", "false")
        a.click(a.cell(8, 7))
        prompt(a, "home", "Save")
        a.ready()
        assert revisions() == 3
        a.open(name)
        expect(a.cell(8, 7)).to_have_attribute("aria-pressed", "true")
        a.click(a.cell(9, 7))
        prompt(a, "close", "Discard")
        expect(p.locator(FRAME)).to_have_count(0)
        assert revisions() == 3
        a.launch()
        a.open(name)
        a.click(a.cell(9, 7))
        prompt(a, "sign-out", "Cancel", "before-logout")
        a.unsaved()
        expect(a.cell(9, 7)).to_have_attribute("aria-pressed", "true")
        # Cancel returns to the desktop's account menu. Dismiss it before
        # interacting with the window controls behind it.
        a.click(
            p.locator(".status-popup[data-status-type=account]").get_by_role(
                "button", name="Close", exact=True
            )
        )
        a.click(a.win.get_by_role("button", name="Minimize", exact=True))
        prompt(a, "sign-out", "Discard", "minimized-logout")
        a.button("Session: Anon").wait_for()
        expect(p.locator(FRAME)).to_have_count(0)
        assert revisions() == 3
        a.sign_in(who, load=False)
        a.launch()
        a.open(name)
        expect(a.cell(9, 7)).to_have_attribute("aria-pressed", "false")
        a.close()
        a.metrics.update(idleSeconds=[seconds, elapsed], automaticWrites=0, manualSaves=3)


def settings(pw, stack, folder):
    with Student(pw, stack, folder) as a:
        a.sign_in("settingsstudent", True)
        a.launch()
        a.hit("new")
        a.l("name").fill("Abandoned study")
        prompt(a, "close", "Cancel")
        expect(a.l("settings")).to_be_visible()
        expect(a.l("name")).to_have_value("Abandoned study")
        prompt(a, "close", "Discard")
        expect(a.page.locator(FRAME)).to_have_count(0)
        a.launch()
        assert not a.request("project-list", {"after": None})["projects"]
        a.hit("new")
        a.l("name").fill("Design on paper")
        a.l("width").fill("45")
        prompt(a, "close", "Save")
        expect(a.l("form-error")).to_contain_text("too large")
        expect(a.l("settings")).to_be_visible()
        a.l("width").fill("16")
        prompt(a, "close", "Save", "settings-prompt")
        expect(a.page.locator(FRAME)).to_have_count(0)
        assert verify_project(a, model("Design on paper", {}))[1] == 1
        a.launch()
        a.open("Design on paper")
        a.click(a.cell(6, 5))
        a.hit("configure")
        a.l("name").fill("Garden on paper")
        a.l("thickness").fill("4.5")
        prompt(a, "close", "Save")
        expect(a.page.locator(FRAME)).to_have_count(0)
        doc = model("Garden on paper", {0: {(6, 5)}}, thickness=4500)
        assert verify_project(a, doc)[1] == 2
        a.launch()
        a.open("Garden on paper")
        a.hit("configure")
        a.l("name").fill("Courtyard on paper")
        a.page.keyboard.press("Control+s")
        a.saved()
        doc["name"] = "Courtyard on paper"
        assert verify_project(a, doc)[1] == 3
        a.tab("make")
        a.hit("history")
        a.click(a.l("edits").get_by_text("Saved r2 · Garden on paper", exact=True))
        expect(a.l("edition-name")).to_have_text("Saved · r2")
        a.download("ai", "renamed")
        assert a.metrics["downloads"]["renamed.ai"]["suggested"] == "Garden-on-paper-history-r2-sheet-01.ai"
        a.close()
        a.metrics.update(unsavedSettingsCovered=True, priorFilenamePreserved=True)


def windows(pw, stack, folder):
    """Cancelling a later exit decision must leave both windows intact."""
    who = "twoworkshops"
    with Student(pw, stack, folder) as a:
        a.sign_in(who, True)
        owner = subject(stack, who)
        names = ["Room A", "Room B"]
        for i, name in enumerate(names):
            a.launch()
            a.new(name)
            a.click(a.cell(i, 1))
            a.unsaved()
        page = a.page
        expect(page.locator(FRAME)).to_have_count(2)
        dialog = page.get_by_test_id("cardboard-save-prompt")

        def exit_with(first, second):
            a.click(a.button("Session: " + who))
            a.click(a.button("Sign out"))
            decisions = {}
            for action in (first, second):
                dialog.wait_for()
                (project,) = [name for name in names if name in dialog.inner_text()]
                decisions[project] = action
                a.click(dialog.get_by_role("button", name=action, exact=True))
            expect(dialog).to_have_count(0)
            assert set(decisions) == set(names)
            return decisions

        cancelled = exit_with("Discard", "Cancel")
        a.button("Session: " + who).wait_for()
        expect(page.locator(FRAME)).to_have_count(2)
        for i, name in enumerate(names):
            frame = page.frame_locator(FRAME).nth(i)
            expect(frame.locator("#project-title")).to_have_text(name)
            expect(frame.locator("#save-status")).to_have_text("Unsaved")
            expect(frame.get_by_test_id(f"cell-{i}-1")).to_have_attribute("aria-pressed", "true")
        assert counts(stack, owner)["webos_cardboard.design"] == 0
        a.click(
            page.locator(".status-popup[data-status-type=account]").get_by_role(
                "button", name="Close", exact=True
            )
        )
        selected = exit_with("Save", "Discard")
        a.button("Session: Anon").wait_for()
        expect(page.locator(FRAME)).to_have_count(0)
        assert counts(stack, owner)["webos_cardboard.design"] == 1
        a.sign_in(who, load=False)
        name = next(key for key, choice in selected.items() if choice == "Save")
        a.launch()
        expect(a.l("projects").locator(".card")).to_have_count(1)
        a.open(name)
        assert verify_project(a, model(name, {0: {(names.index(name), 1)}}))[1] == 1
        a.metrics.update(cancelled=cancelled, completed=selected)
        a.close()


def restart(pw, stack, folder):
    """A connected student can finish unsaved work after the gateway returns."""
    with Student(pw, stack, folder) as a:
        who, name = "studiodraft", "Work in progress"
        a.sign_in(who, True)
        a.launch()
        a.new(name)
        a.click(a.cell(4, 7))
        a.save()
        original = model(name, {0: {(4, 7)}})
        first, n = verify_project(a, original)
        assert n == 1
        a.click(a.cell(5, 7))
        a.unsaved()
        a.metrics["liveRestart"] = a.restart_desktop(who)
        a.unsaved()
        expect(a.cell(5, 7)).to_have_attribute("aria-pressed", "true")
        assert verify_project(a, original) == (first, 1)
        assert sum(op == "project-save" for op, code in a.metrics["operations"]) == 1
        a.shot("kept-draft")
        a.save()
        updated = model(name, {0: {(4, 7), (5, 7)}})
        second, n = verify_project(a, updated)
        assert second["id"] == first["id"] and n == 2
        a.close()
        a.sign_out()
