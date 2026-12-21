# Browser QCodex and WordCraft

## Workbook check on 21 December 2026

The next isolated profile adds GridCraft. Its signed-site acceptance is pending. It retains the previous WordCraft and QCodex bundles and pins each GridCraft window to one complete engine edition. Both the desktop and the 390-pixel touch simulation passed the 23 GridCraft and 20 WordCraft tool checks on software rendering. A fresh ARM64 browser session reopened a paused goal without generating. Explicit `/goal resume` continued once. The goal check used a scripted provider and temporary PostgreSQL.

Before enabling GridCraft, verify the [workbook release checks](browser-qcodex-179-review.md#gridcraft-workbook-review). Keep the preceding bundle and its native resources reachable for existing tabs. Restore the previous profile, registry and cache metadata together if the new build fails. Recheck both editors from Files after a switch.

## Follow-up in review on 21 December 2026

The [browser guide](https://github.com/CC-David-CC/webos-qcodex/blob/02bad696bbde0a4a89db56ad9788a5ac0f1ed17453dee269a410ec6cb959a378/docs/browser-qcodex-179.md) explains the WordCraft path aliases, browser profile and PdfCraft test fix. Repeat a new document, an occupied destination and a deliberate retry using `Documents/`. Compare the two originals and the new file after a fresh login. Open F2 immediately after a new guest starts. Check /model and the previous chat’s saved selection after a restart. Record billing and interruptions separately. This update leaves the editor profile, relay and native CLI unchanged.

## Signed results on 20 December 2026

Viewer `e0108600` passed the joint edit that failed on `e53b1849`. In two independent R730 tests, the person typed a note during a model turn, changed workspaces and returned. QCodex changed one number and saved the copy. Ctrl+Z removed only the person’s note and Ctrl+Y restored it. Fresh downloads, direct inspection of the DOCX XML and reopened documents confirmed the bold title and all four paragraphs. One test on Intel UHD 620 cost 4,893 CC. Another on RTX 3070 cost 9,717 CC. The graphics adapters rendered the editors in the browser.

A separate software-rendered test covered window controls, reconnecting and focus without generation. A later signed test detected an existing filename before writing, preserved the draft and saved under a new name on a second instruction. Esc stopped a read-only reply before any editor action. Interrupting an actual write and encountering a new file at the instant of saving remain separate checks.

Read the [example prompts and results](browser-qcodex.md), the [28 observed and 274 reviewed app functions](browser-qcodex-tools.md) and the [source record](browser-qcodex-sources.md). See the component guides for [Browser QCodex](https://github.com/CC-David-CC/webos-qcodex/blob/5cd4b76dadacdf63a1cb199c8b40bea426f22f8d1fbd4c8c8f2ae8412150fccd/docs/browser-qcodex-179.md), [Desktop](https://github.com/CC-David-CC/desktop/blob/4c0513fc2aa65f7a539b4323a76184e9da2ff8f4/docs/browser-qcodex-179.md) and [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/faf29c1b4c1f91dc82b063f81518507b9f0e84d9/docs/browser-qcodex-179.md). Use the [release checklist](browser-qcodex-release-checklist.md) after each batch.

## Chat and guest startup

The browser uses `qcodex resume` to open a saved chat. In the chat, use `/goal resume` to continue a paused goal. Choosing a chat or inspecting its goal should leave it idle.

The WebOS terminal starts Bash while Python and the CLI warm up. Each VM receives one settings file before the first shell or a saved conversation opens. The file can include more than 65,535 bytes of tool definitions. The launcher sends UTF-8 data over standard input, verifies its digest in the disposable VM and replaces the settings file only after that check passes. It keeps the selected thread ID as a distinct validated argument. Returning to Bash preserves changes made through `/model`.

## Releasing editors in groups

A mixed viewer can set `qcodexEditors` in `viewer-profile.json` to an array of packaged editor IDs. Start with `["wordcraft"]` when WordCraft is the only newly prepared editor. An empty list disables these editor providers. Omitting the field keeps the full viewer behavior. Add an editor only after checking both the app wrapper and its native engine. Keep the previous hashed files for tabs already open.

Desktop still checks account ownership and editor availability. WordCraft verifies its catalog before registering tools. The signed service verifies each namespace. A missing or altered WordCraft catalog left Weather, Files and Desktop available in the first browser rehearsal. No command from a saved chat is authority to modify a document.

The fully qualified identity is `mcp__<app>__<function>`. For example, the wire namespace `mcp__wordcraft` and function `save_document` identify `mcp__wordcraft__save_document`. Do not treat assistant prose as a request to execute a function.

## Reproduce the checks

In the browser QCodex checkout, run `node --test tests/config-stream.test.mjs tests/desktop.test.mjs tests/saved-chat.test.mjs tests/warm.test.mjs`. In Desktop run `node --test tests/qcodex-editions.test.mjs`. Use an isolated account to create a DOCX with a bold title and two paragraphs, type an additional note in the editor, change workspaces, save, and inspect the downloaded DOCX after closing and reopening. Repeat with an existing filename and a cancelled save. The original and the human note must survive.

The 20 December 2026 browser rehearsals covered a 28-function release profile, including 20 WordCraft functions, and a 274-function full configuration. The latter used fixtures for six catalogs. These are separate scopes. The full set of editors still needs independent verification with actual packaged assets.

This source review retains the existing public guest build inputs. The browser integration tests used a separately supplied pause-aware 0.179.0 runtime. Reproducing a deployed edition also requires its matching runtime locks, native source and guest build receipts.

## Keeping the document intact

A WordCraft selection stays active after formatting. Typing replaces the selection. For a new document, enter all paragraphs in one `type_text` call with `paragraphs` enabled. Select the unique heading and format it last. To append later, move the linked cursor to the end with `caret.docEnd` first. Recheck the selection after any unexpected edit. Read the document before saving and verify both text and formatting afterwards.

The original R730 goal test on release `20fa10b5` successfully opened WordCraft, saved a DOCX and used Files to open it again. The model applied bold, then typed over the selected heading. Independent inspection of the downloaded file found two body paragraphs and no heading. The test runner interrupted recovery. The model also attempted an unsupported command and printed a tool tag as ordinary text. Only registered structured calls should run. Updated examples demonstrate formatting a heading last. The later signed goal on `e53b1849` preserved the heading.

A separate ARM64 test used the real browser editor with a scripted provider, a simulated workspace switch and temporary storage. A human entered a note from the keyboard while an agent had an edit prepared. The stale edit was refused. A fresh read and a new selection preserved the note and the agent's edit in the reopened document. All 15 WordCraft calls had one matching output in the saved goal.

## A slow first launch

A 52-second delay once left WordCraft open without a link. An intermediate build waited 90 seconds. On `e0108600` the 90-second mark displays a progress message and the wait continues for the original editor. A pending blank editor prevents a duplicate blank launch from the same terminal in the same workspace. Changing focus cannot authorize a different editor. Manual launches stay independent.

Run `node --test tests/qcodex-wordcraft-delay.test.mjs tests/qcodex-launcher.test.mjs` in Desktop and `node --test tests/wordcraft-guidance.test.mjs tests/desktop.test.mjs tests/config-stream.test.mjs` in the QCodex checkout. The delay tests simulate editor readiness. Repeat with an actual slow connection to check perceived latency.

## Saved model selection

Choose a model and reasoning level in QCodex with `/model`. Start a chat, send a message, let the conversation finish saving, then exit. From a fresh terminal run `qcodex resume` and select that chat. Check the footer before sending a new message. Repeat from the saved chat picker.

With **Use saved model and reasoning on resume** enabled, the selected conversation should recover its recorded settings. A new chat still uses the selected starting model. If the saved model or reasoning setting is unavailable, choose a starting model and turn the option off explicitly. Verify that opening a conversation leaves any goal idle and incurs no model charge.

On browser release `20fa10b5`, an ordinary R730 request created a WordCraft document, wrote its body first, and formatted the heading last. A separate signed browser downloaded the DOCX, checked all three paragraphs and bold formatting, reopened the file and confirmed it was unchanged. This ordinary request succeeded without assistance. The multi-step goal failed on that edition. The retest on `e53b1849` passed.

## WordCraft on slow connections

QCodex waits for the original WordCraft window to finish opening. After 90 seconds the status tells you that the editor is still loading. You can keep using another workspace. Once the same editor is ready, QCodex can continue without opening a duplicate window or asking you to reconnect. Keep your original tab open.

Closing that editor, stopping the original request, switching the document or signing out ends the wait. A reported startup failure also ends it. A later manual retry starts independently. When an editor cannot report a network error you can still close its window. The outer native MCP client has a one-day backstop for the three services that can open WordCraft. Routine commands retain their original process deadlines. No inference, billing or worker configuration is involved.

### Reproduce the slow path

Delay the engine response for 96 seconds while creating a new document, and for more than two minutes when reopening a verified copy. Switch to another workspace during the delay. Look for one window, one matching command result, an active link to the right document and no focus change. Close the editor in a separate trial before readiness and check that no late edit runs. Also verify a failed startup, manual recovery and a fresh document replacing the old one.

The 20 December rehearsal with the previous viewer found a 90-second connection deadline and a separate two-minute wrapper deadline. Browser tests use a local copy of the engine with delayed delivery so production networking stays unchanged.

### Focus during startup

WordCraft keeps the embedded editor inactive until startup succeeds. A person typing in another workspace should stay in the same field while the editor initializes. Verify this by typing before and after readiness without clicking back in the field. Check both new documents and existing files.

A signed ARM64 browser test on `e53b1849` completed a real R730 goal, saved a DOCX, reopened it and confirmed the three paragraphs and bold text against the saved XML. A cold resume kept the selected model without generating another reply. The editor loading checks use controlled network delays separately.

Earlier joint-edit failure on `e53b1849`. Human typing changed the revision mid-turn. The editor refused subsequent commands until the agent refreshed its document list. The file on disk remained unchanged and the agent reported failure. The fresh-read behavior below resolved this case in the signed tests on `e0108600`.

### Read again after a human edit

When someone types in the linked WordCraft document, QCodex can request the updated contents with `get_text` or `inspect_document`. A successful read resets the agent cursor. The agent must reselect the intended text. The browser discards queued actions from the same model reply so they cannot use the new cursor.

If an attempted edit targeted an earlier revision, use `list_documents` to check the document, read it again and make a new selection. Check the resulting text before saving. Do not repeat an edit whose outcome is unknown.

For acceptance, type a note at the end of a test copy while the agent is working. Switch workspaces, then ask for one number to change. Check that the note, number, formatting and personal Undo history all survive. Close and reopen the saved copy and compare it with the original. Treat automated tests with simulated model output and tests of a live model as separate results.
