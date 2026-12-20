# Publish qcodex with a WebOS edition

Use this checklist for the separate signed-in ARM64 app. For first-time installation see the [private service instructions](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-warm/server/README.md). An upgrade from the credit release needs the existing account and metering schema, the same managed credential and the existing scoped compute balance reader. No new database grants, pricing changes or worker restarts are needed.

## Check a drawing or spreadsheet

Sign in and open **Programming**, then **qcodex**. Start the terminal. Check the separate Python and qcodex indicators. When qcodex is ready, run `qcodex`. These [example requests](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-warm/README.md#try-a-drawing-or-spreadsheet) use an empty drawing or sheet.

Signed-in qcodex can launch apps and link one editor without confirmation dialogs. Use **×** on the link bar to disconnect. **View** shows the linked editor and keeps it connected. **Undo** and **Redo** use the editor's own history. Save in the editor and reopen the file in Files to keep working later. Closing the editor link leaves the terminal's normal access to your Files in place.

### Write together in WordCraft

1. In WebOS, open **Programming**, then **qcodex**. Choose **Open terminal**, wait for qcodex to become ready and type `qcodex`. Try “Open my PicnicPlan.docx in WordCraft, read it, and add one short paragraph about games. Keep my writing. Read the result back.”
2. Check the filename above the terminal. Click into WordCraft and type a note. The small flag marks qcodex’s cursor. You can switch WebOS workspaces and come back. Keep both windows open. A change to the draft makes qcodex check the current text before revising its plan. This can include your unsaved writing in the chat.
3. The link bar **×** and `/exit` disconnect live editing. Esc and Ctrl+C leave the link intact. **Undo** and **Redo** apply to the latest changes in the same order for both of you. Review the draft. Save with **Ctrl+S** and reopen it from **Files**. Saving as a new file needs a new link.

Desktop, the qcodex app, the account adapter and the WordCraft web engine must ship together. Build the engine from a clean pinned WordCraft tree with its pinned fonts, translations and release profile. Verify every file in the engine receipt. Rebuild both browser bundles, retain the previous content-addressed assets, and publish the new catalog, edition, cache rules and viewer receipts together. Compare both live roots and take the shared deployment lock before updating. Roll back the complete viewer edition with its cache rules if the signed checks fail. No Linux disk, model, worker or pricing change is required.

### Check typing after a workspace change

Switch to another WebOS workspace while WordCraft has the caret. Return and type immediately, without clicking the page first. Repeat with a single letter, a space and a short word. Select the text and read it back. Also check a change of file, a click elsewhere and a dialog during the redraw. Run the Desktop regression with `python3 tests/qcodex-workspace.py` from the Desktop checkout with Playwright and Chromium installed.

On a desktop keyboard, WordCraft may need another frame before the document accepts text. Desktop keeps early plain typing in memory for that return only, for up to five seconds. It inserts the characters through the same input when ready. A change of target cancels the handoff. No typed text goes to a different editor or to a server through this mechanism. The same document and normal keyboard shortcuts remain under the user's control. IME composition and touch keyboards require separate testing.

### Check terminal keyboard focus

Run `python3 tests/terminal-focus.py` from Desktop with Playwright and Chromium installed. Repeat with the packaged Terminal (ARM64), Terminal and qcodex. Type part of a command, then click the title bar of Files and type more. The command must stay unchanged. Pressing Ctrl+C in Files must leave the shell running. Try a title bar drag and a resize with an input focused in the other window.

With no other field focused, return by clicking or dragging the terminal title bar. Repeat through the task preview and after switching workspaces. Type immediately, then interrupt a foreground command with Ctrl+C. Check maximize, restore and tiling. On a touch device, repeat with a shell where you already typed and an untouched shell. Only the former should request keyboard focus on return. Also check access to the toolbar with Tab, the qcodex Apps search, input method composition and a second session finishing startup in the background. Changing focus must leave the editor link and any running job intact.

While signed in, type part of a command in ARM64 and switch to a qcodex shell. Click the ARM64 title bar, type a suffix immediately and verify that only ARM64 receives it. After changing accounts or replacing that window, the prior shell must stay unfocused.

### Check the first qcodex launch

The first plain `qcodex` in `/workspace` uses a prepared terminal. Check that Bash works during startup. As soon as **Ready** appears, launch qcodex and enter `/model` at the first prompt. The picker must show all three models. Dismiss it with Esc, rename a test chat with `/rename Offline check` and type `/exit` to return to Bash. Every other fresh launch waits for the native CLI to configure the session in the current directory. Saved chats keep their own selector.

From `apps/qcodex` with Playwright, Chromium and the pinned xterm package installed, run `python3 tests/history-browser.py --startup 68x36 --runtime "$runtime" --disk "$runtime/linux.erofs"`. Set `runtime` to the packaged qcodex guest directory. Repeat with `38x24` and `20x4`. The smallest case enlarges the terminal after startup so the model names fit. These checks use local assets, a temporary account fixture and no model requests.

In `apps/qcodex`, run `python3 tests/test_model_profile.py` and `python3 tests/history-browser.py --defaults root --runtime "$runtime" --disk "$runtime/linux.erofs"`. Repeat with `folder` and `resume`. Check the saved model and reasoning effort after `/exit`, when switching between `/workspace` and Documents in both directions, and after reopening a saved chat. Expect no override warning or model requests. A new terminal must start with its own chooser.

Repeat with `--defaults paths`. The test rejects a deleted folder, starts in a folder with quotes and spaces, tries an early draft during startup and opens the model picker at the first prompt. The draft must never run in Bash. Confirm that the CC panel explains how to interrupt the current turn and that Saved chats explains how to check a goal after restoring messages.

## Update the two terminals

Build Terminal (ARM64) first. qcodex imports `output.mjs` and `workspace.mjs` from the Terminal (ARM64) checkout. Pin that exact revision in the WebOS parent and rebuild qcodex against it. Keep both Linux disks separate. A change to the shared browser code requires new app bundles for both launchers. Check the bundle hashes in the app catalog and update the [public cache edition](PUBLIC-APP-CACHE.md) in the same release.

1. In `apps/terminal-arm64` and `apps/qcodex`, run `node --test tests/*.test.mjs` with the parent dependencies available.
2. Sign in to a test account. In both shells, type quickly, correct a word with the arrow keys and Backspace, and paste a command. Check that **Ctrl+C** interrupts `sleep 20` and returns a prompt. Confirm the shell still controls hidden input.
3. Run `ls` and `ls -la` from `/workspace`. Each listing of the default home folders should make one Files list request. Repeat across the 2.5-second desktop refresh. On a large folder, check that metadata refreshes in groups as the walk continues. Add a file from Files, list the folder again, and verify that opening the file reads the latest contents.
4. In qcodex, press Tab to complete a directory in Bash. Run `qcodex`, type a long sentence quickly, correct it, clear it and paste two lines. Check that pasted text waits for Enter. Time the first line during startup separately from a second line after the program has finished loading. Type another shell command while output scrolls and check it runs just once. Measure the time between the final key and its appearance on screen. Repeat after startup. Exit with `/quit`.
5. When changing qcodex's Rust interface, follow its [ARM64 recipe](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-warm/guest/native/README.md). Rebuild the native pair and guest, check the program and disk hashes against both lock files, then rebuild the qcodex bundle and cache edition. Retain the previous disk for running clients and rollback. Check that the standalone ARM64 guest is unchanged.
6. Compare the Linux disk and runtime hashes with the previous edition. Keep the existing disk hashes for a browser-only change. Run the [packaged guest tests](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-warm/guest/GUEST.md#test-the-interactive-prompt-without-an-account) against the new assets. A quick `/quit` followed immediately by Enter should return to Bash. Verify both launchers after cutover, including switching to WordCraft and returning to the terminal.

## Check automatic desktop access

Publish Desktop and the Terminal (ARM64) and qcodex browser bundles together in one cache edition. Reuse the pinned guest disk and CADCraft engine when unchanged. Verify that a fresh browser receives all three builds. Save drafts before refreshing an older tab.

1. Ask qcodex to open WordCraft, write a heading and a body, italicize the body, then add another paragraph. Verify the full text in WordCraft and the model read-back. Expect no launch or link dialogs.
2. In Bash, repeat the insertion with text still selected. Require a refusal before editing and an unchanged document. Use `webos call LINK move-cursor '{"position":"end"}'` to append safely on that same link. Verify Undo and Redo. An uncertain command result must still stop the link. With the WordCraft writer, select different words as the person and the assistant. Verify that a manual edit rejects a stale replacement, returns fresh text and retires the previous link. Switch between two workspaces during edits. Neither terminal may see or edit the other document. Test a queued cancellation and shared Undo and Redo.
3. Replace a document after listing its window and confirm that the old choice cannot link to the replacement. Verify Esc, Ctrl+C and rejected guest commands `webos release LINK` and `webos stop` preserve the link. Verify that `/exit` returns to Bash with the document open and unlinked. Reconnect. After closing the link with **×**, verify that the old link fails and a new link works immediately. Check that AI Chat and Open WebUI retain their own confirmation rules.

## Check open windows and keyboard focus

1. Run `python3 apps/qcodex/tests/windows-browser.py` and `python3 platform/desktop/tests/qcodex-desktop.py` with Chromium installed for Playwright. Repeat at desktop width and on a phone. Check empty, duplicate, loading, connected and unavailable rows. Keep filenames out of unlinked guest results.
2. While the shell or WordCraft has keyboard focus, switch to another workspace and back, then type without clicking again. Verify the exact insert position. Repeat during a delayed background command. New focus, dialogs and document replacement must win over delayed focus restoration.
3. Save the test document, reopen it from Files and inspect the downloaded DOCX text and formatting independently. Record manual save steps separately from model-driven operations.

## Release the drawing controls

Use the CADCraft and Desktop pins from the same parent as the qcodex pin. The drawing controls alone require no change to the guest disk, private service, credit policy or model settings. The qcodex browser bundle supplies the terminal commands when a new terminal starts. Reopen qcodex and CADCraft on the new edition before testing.

1. In the CADCraft checkout run the web crate tests with `cargo test --locked -p cadcraft-web`. Use the pinned fonts and translations. Build from `apps/cadcraft-web` with `trunk build --locked --release`. Package the entry page, generated JavaScript, WebAssembly, snippets and notices with the matching source commit, source tree and file digests. Keep the generated WebAssembly outside Git.
2. Include this engine and the CADCraft account host when building the viewer. Use the viewer builder's external bootstrap, retain prior immutable assets and publish the new catalog and edition marker together. Never replace a file under an existing immutable hash. Check both viewer roots after the switch.
3. Test a rectangle and circle in a signed-in model-space drawing. Check count and coordinates, history, handoff, Stop during a queued edit, selection of a second window, and a DXF save and reopen. Test GridCraft entry and read-back separately. Verify that the two chat clients have gained no CAD command permissions. Keep the previous viewer, gateway root and header configuration available for one rollback under the shared lock.

## Assemble from source

1. Resolve the approved WebOS parent, the Desktop Git submodule and the full SHA-256 commit of `apps/qcodex` in `component-sources.json`. Check the published branch tips, all component pins and both current viewer roots. Preserve the live launcher catalog, including the Public Safety entries, Files integration, other apps, chat clients and protected previews.
2. Use the [guest recipe](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-warm/guest/GUEST.md) with the pinned ARM64 base, runtime archive, CLI and notices. Rebuild the guest after any wrapper change. Verify the wrapper, disk and reassembled compressed pieces against the guest and runtime locks. Keep all generated outputs outside Git. Keep the original Terminal (ARM64) disk separate and verify it against its own lock.
3. Use the viewer builder with `--terminal account-home --qcodex-inputs DIRECTORY`. Check the new qcodex bundle and all source digests. Retain previously published immutable directories and disk paths so older tabs still load. Follow [Public app caching and editions](PUBLIC-APP-CACHE.md) for the new edition marker and both header policies. Verify the profile, the two launch catalogs, existing previews and the digest of every file in the final release.
4. Prepare the matching `webos_qcodex` package and `scripts/run_development.py` for the signing gateway. Its balance callback must use the authenticated account's compute statement. Keep the guest and browser free of account credentials. The split signing process stays in accounts-only inference mode. The public Responses adapter and inference workers retain their own configuration.

## Rehearse and release

1. Run the component tests, including the large-request loopback test, the browser selection check, Desktop's qcodex and both chat regression suites. Verify the parent gateway and public cache tests. Confirm remote image references are rejected before key access. Check both the 8,192-token trial and 32,768-token funded paths, and the 512-token title default. A retry requires an exact zero-cost busy refusal and must stop on cancellation.
2. Use a synthetic account and disposable documents. Exercise app search, launch, two open documents, editor selection, text and cell read-back, PDF controls, Undo, Redo and GridCraft AutoSave. Test Stop, takeover, session change and an old link. Check the phone controls and Back to qcodex. Verify embedded image contents with a prompt that omits the answer. Compare request IDs and the CC panel against posted charges and check for open holds.
3. Under the shared deployment lock, verify current service paths, hashes and health. Back up the gateway configuration and its overrides, both viewer pointers, headers and the qcodex schema with a verified restore listing. Keep the original database recovery point and protected credentials available. Verify the rollback commands and both staged configurations before a switch.
4. Wait for a quiet window with no active signing requests, chats, generation or pending settlement. Recheck immediately before switching. Install the reviewed signing gateway first, then switch both viewer roots and the generated cache rules. Verify unauthenticated refusal, authorized access, edition, old asset URLs, served digests, health and the browser workflow. Clean up only the synthetic account data after reconciling receipts.
5. If a gate fails, keep the previous release active or restore both previous viewer pointers, header configuration and gateway override under the same lock. Recheck both roots, services, retained assets and the accounts-only setting. Preserve user files, conversations, credentials and posted receipts. Do not restore an old database over newer user activity.

Existing tabs can save work before choosing **Update** and **Reload now**. An old guest keeps its original 1 MiB envelope until the app is reopened on the new edition.

### Model selection

The starting GPU defaults to llm-49. Type `/model` in qcodex to change GPU
and reasoning during a conversation. A newly selected GPU may process the
entire existing context. The browser opens a model-bound gateway session
when first needed and keeps charge lookups on the session used for each
request. Conversation storage and linked editors stay on the initial session.
The CPU checkpoint continuations cannot start independent conversations.
Qwen4 on llm-49 supports images and stays the default. R730 Qwen4 and
NemoChonk on llm-60 accept text and tool results. NemoChonk has a 400,000
token context and 32,768 token output limit with an 8,192 token default. Low is the launcher default.
High and Max (xhigh) are available. The Linux disk stays pinned and an isolated
launcher adapts the catalog in each guest. Both the browser and the signed-in
gateway verify the selected ID for every request. Deploy the gateway from the
same app commit as the viewer. Roll back both together.
