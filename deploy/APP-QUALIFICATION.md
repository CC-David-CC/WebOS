# Qualify every WebOS app for everyday use

Work through the launchers available in the live ksu.codes Apps menu. Give each app a useful, simplified phone workflow. Prove that a person can launch it, do real work, keep the result where the app supports saving, and come back to that result. Test in desktop Chromium and Chrome on the physical Samsung Galaxy S10+ over authorized wireless or USB ADB. Keep the evidence and instructions for each app in its source silo.

## 1. Set the scope and order

Start from the live viewer manifest and the launcher review in the WebOS queue. Map every launcher to the repository that owns it, its actual entry point, its build recipe and any shared service, engine or worker it needs. Identify guest, registered, approved and owner access where applicable. Include previews and restricted apps in the review. Record dependencies under the apps or services that use them.

Test the Desktop, Files and Accounts first because other results depend on them. Start the app-by-app work with WordCraft and Python Notebook, then cover the other editors and document apps, MailCraft and Chat, developer tools and simulators, media and creative apps, maps, and games. Independent app source review, fixture preparation and isolated desktop testing may run in parallel. Give each worker its own app, test profile and evidence directory. Keep shared platform changes, the shared physical phone and production cutovers coordinated in order. Record the exact evidence for each app before releasing it. When a blocker requires the owner, record the failing step and continue independent work.

Give desktop functional coverage priority within each app. Aim to reach the 80% desktop target early in the pass. Keep the phone work focused on the everyday tasks phone users need, including the complete usable file cycle. Verify those tasks on the physical phone and save screenshots before calling that track complete.

## 2. Define the useful 20% for each app

Before fixing an app, list its distinct workflows in plain language and select at least one fifth, rounded up, as the phone baseline. Count completed workflows a user recognizes, such as importing a dataset and exporting a result, editing and reopening a document, or loading firmware and seeing serial output. The launcher, menus and individual taps are setup steps in those workflows.

Always include the app's main purpose and the complete file cycle wherever the app supports it. If an editor opens, creates, saves and exports files, test those actions even when that exceeds 20%. For a viewer, open a real supported file and use its primary viewing tools. For a game, play a full round through scoring or restart and verify resume where available. Record exactly what the simplified phone workflow covers and identify additional desktop workflows for later review.

## 3. Reproduce, fix and retest the normal workflow

Start from the launcher in a clean session and test the app in the current release or an exact local copy. Exercise the normal controls. Save a reproducible input and record the symptom, device, viewport, browser version and viewer or component pin. Fix shared behavior in its owning WebOS component. When apps bundle copies of a shared runtime, reuse portable fixes in each copy and verify the app's own workflow. Fix app-specific behavior in the app's own repository on a WebOS branch. Preserve the existing desktop workflows.

Reuse a disposable QA account for ordinary app checks. Use a separate identity or a fresh browser profile when the workflow needs to prove signup, account isolation, guest behavior or persistence across sessions.

For file-capable apps, start with a real representative input. Open or import it, perform an edit or operation, save or export it, close the app, and reopen the result. Compare the reopened content or exported bytes. Check the native picker and WebOS Files handoff where supported. Use a usable error case, such as an invalid input, a cancelled picker or an unavailable save target, and verify that edits survive a retry. In guest mode verify the stated browser storage lifetime. In a signed-in disposable account, reopen server-backed work from a fresh session. Where an app keeps temporary files, show the user how to move the result into My files.

For each supported file type, check that Save As suggests a readable name and the normal editable extension. Test a name typed without an extension, an explicit supported format, and saving a second time to the same file. Keep the existing name and format when saving edits. Test export separately from saving the editable project. In My files, open the result through its normal file action and confirm the intended app receives the file with its content intact. When formats share an extension, exercise the default routing and the appropriate Open With choices. Fix the association or the app's handling where the check fails.

For Python Notebook, open a notebook or dataset, run a real Pyodide cell, save the editable notebook, export a Python-generated file where applicable, and reopen both from Files. For the hardware simulators, use small reproducible fixtures and assert a known result. Examples include a Pico GPIO transition, Arduino serial output, an HDL waveform, a circuit voltage or an emulator boot message followed by a command. A physical-board test is a separate result for an app that supports board interaction and has the required hardware available.

## 4. Qualify the phone, tablet and desktop experience

Use Chrome on the physical S10+ for the chosen workflow. Use ADB to confirm the device and browser version, capture screenshots and collect diagnostics in a disposable session. Finish the portrait pass across the launcher inventory before the phone landscape pass. Open the software keyboard and confirm that the focused field, save controls, dialogs and status messages remain visible and reachable. Check touch targets, scroll behavior, labels, dark contrast, clipboard and native file selection where applicable.

Check the full menu and toolbar in portrait. Tap the controls at the edges, open a representative submenu, and scroll any list that extends below the screen. If controls move into an overflow menu, verify that the menu is visible and that touching it reaches the hidden commands. Treat a clipped or untappable control as a usability failure even when a shortcut or another route can perform the same action.

If an app cannot deliver the useful 20% workflow within a phone window after testing a compact layout, have its launcher open a readable explanation of the minimum tested window size. Offer landscape, tablet or desktop only where the workflow passed there. Keep the app closable and preserve any work when a supported window becomes smaller. Verify the explanation and recovery path on the S10+ and record the app as phone-limited. Count a phone pass only after a useful workflow passes.

When a workflow requires a physical keyboard, mouse, or supported agent controls, record the required input and test the workflow with it. Record input-dependent results alongside the touch-only results. Count a touch-only pass when the chosen workflow succeeds with the phone's touchscreen and software keyboard.

On a phone, the open app should use the available screen and the WebOS app bar should return when the app is minimized or closed. At tablet size, exercise the main controls by touch and check the app bar and normal navigation. Use a physical tablet when available and record whether the test used a device or emulation. In desktop Chromium, replay the main workflow with mouse and keyboard. Check any behavior that the same fix could affect, such as file recovery, app startup or a second open window.

## 5. Record evidence in the owning app silo

Update the app's existing WebOS documentation or add a concise `WEBOS-QA.md`. Record the tested source and viewer pins, the build and launch instructions, access requirements, the phone workflow and how it meets the 20% target, the test fixtures and expected results, the exact devices and browsers, and the steps to reproduce outstanding issues. Link the local and hosted results and rollback where applicable.

Capture a clean physical-phone screenshot of the result and a screenshot of the key interaction or save step when it helps someone understand the workflow. Include a desktop image when it illustrates a different layout. Use synthetic data and disposable accounts. Prepare small, captioned images suitable for GitHub and keep logs or screenshots containing private information outside published repositories. Failed or blocked checks need evidence and an explicit status so the next person can reproduce them.

Keep three separate columns in the progress matrix.

| Column | What to record |
| --- | --- |
| Physical phone workflow | List the chosen workflow and its result on the S10+. Use a small test with a recognizable result, such as Hello World, Blink or a completed first level. Record the count passed, scoped total, and percentage for that app. |
| Desktop parity | Record the count passed, scoped total, and percentage for that app. List partial paths and remaining gaps individually. The target is at least 80%, and apps can progress to 95% or higher. Label owner estimates and indicate when the test scope is still open. |
| GitHub phone evidence | Link the reviewed physical-phone screenshot in the app's authorized GitHub repo. Count it after the 20% phone workflow passes and the link has been verified. Target 95% of the fixed inventory, which is at least 132 of 138 launchers. |

Use Queued, In progress, Working partial, Failed, Blocked or Complete for each track. Every progress update should give totals and name the apps whose status changed, with evidence and the next check. Keep the central matrix current even when a component's work is paused.

Report each app's workflow percentage alongside the number of launchers that met a target. Record a pending scope for apps without a workflow list. An integration with a defined scope and few passing workflows can report below 20%. Keep phone and desktop results visible on their own.

## 6. Release qualified changes and verify again

Build and verify app fixes in a local or isolated installation first. Keep changes pinned by component and keep the full launcher inventory visible in the central queue. With approval for a live release, deploy the qualified change to ksu.codes, verify the hosted assets and replay the normal workflow again. Record the rollback and verify that existing account files, app settings and service state remain intact.

The goal is complete when every launcher has an evidence-backed outcome. Apps qualify when their selected workflows pass in desktop Chromium and on the physical S10+, with tablet layout, file handling and simulation evidence where applicable. A blocked or limited launcher stays visible in the queue with its exact condition and an owner decision about its release status. The final report totals the qualified apps, open fixes and approved limitations, and links to each app's evidence.
