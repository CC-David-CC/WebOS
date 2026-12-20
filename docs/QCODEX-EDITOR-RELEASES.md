# Browser QCodex and WordCraft

The browser uses `qcodex resume` to open a saved chat. In the chat, use `/goal resume` to continue a paused goal. Choosing a chat or inspecting its goal should leave it idle.

The WebOS terminal starts Bash while Python and the CLI warm up. Each VM receives one settings file before the first shell or a saved conversation opens. The file can include more than 65,535 bytes of tool definitions. The launcher sends UTF-8 data over standard input, verifies its digest in the disposable VM and replaces the settings file only after that check passes. It keeps the selected thread ID as a distinct validated argument. Returning to Bash preserves changes made through `/model`.

## Releasing editors in groups

A mixed viewer can set `qcodexEditors` in `viewer-profile.json` to an array of packaged editor IDs. Start with `["wordcraft"]` when WordCraft is the only newly prepared editor. An empty list disables these editor providers. Omitting the field keeps the full viewer behavior. Add an editor only after checking both the app wrapper and its native engine. Keep the previous hashed files for tabs already open.

Desktop still checks account ownership and editor availability. WordCraft verifies its catalog before registering tools. The signed service verifies each namespace. A missing or altered WordCraft catalog left Weather, Files and Desktop available in the first browser rehearsal. No command from a saved chat is authority to modify a document.

The fully qualified identity is `mcp__<app>__<function>`. For example, the wire namespace `mcp__wordcraft` and function `save_document` identify `mcp__wordcraft__save_document`. Do not treat assistant prose as a request to execute a function.

## Reproduce the checks

In the browser QCodex checkout, run `node --test tests/config-stream.test.mjs tests/desktop.test.mjs tests/saved-chat.test.mjs tests/warm.test.mjs`. In Desktop run `node --test tests/qcodex-editions.test.mjs`. Use an isolated account to create a DOCX with a bold title and two paragraphs, type an additional note in the editor, change workspaces, save, and inspect the downloaded DOCX after closing and reopening. Repeat with an existing filename and a cancelled save. The original and the human note must survive.

The 20 December 2026 browser rehearsals covered a 28-tool WordCraft release profile and a 274-tool full configuration. The latter used fixtures for six catalogs. These are separate scopes. The full set of editors still needs independent verification with actual packaged assets.

This source review retains the existing public guest build inputs. The browser integration tests used a separately supplied pause-aware 0.179.0 runtime. Reproducing a deployed edition also requires its matching runtime locks, native source and guest build receipts.

## Keeping the document intact

A WordCraft selection stays active after formatting. Typing replaces the selection. For a new document, enter all paragraphs in one `type_text` call with `paragraphs` enabled. Select the unique heading and format it last. To append later, move the linked cursor to the end with `caret.docEnd` first. Recheck the selection after any unexpected edit. Read the document before saving and verify both text and formatting afterwards.

The original R730 goal test on release `20fa10b5` successfully opened WordCraft, saved a DOCX and used Files to open it again. The model applied bold, then typed over the selected heading. Independent inspection of the downloaded file found two body paragraphs and no heading. The test runner interrupted recovery. The model also attempted an unsupported command and printed a tool tag as ordinary text. Only registered structured calls should run. The new examples in this review address these mistakes. Repeat the natural-language case on the integrated release before counting it as a pass.

A separate ARM64 test used the real browser editor with a scripted provider, a simulated workspace switch and temporary storage. A human entered a note from the keyboard while an agent had an edit prepared. The stale edit was refused. A fresh read and a new selection preserved the note and the agent's edit in the reopened document. All 15 WordCraft calls had one matching output in the saved goal.

## A slow first launch

A delay of 52 seconds used to leave WordCraft open without a linked editor. Desktop now allows 90 seconds for that window. A pending blank editor prevents a duplicate blank launch from the same terminal in the same workspace. If loading outlasts the wait, the user can connect the original window from Apps once ready. Changing focus does not authorize a different editor. Manual launches stay independent.

Run `node --test tests/qcodex-wordcraft-delay.test.mjs tests/qcodex-launcher.test.mjs` in Desktop and `node --test tests/wordcraft-guidance.test.mjs tests/desktop.test.mjs tests/config-stream.test.mjs` in the QCodex checkout. The delay tests simulate editor readiness. Repeat with an actual slow connection to check perceived latency.

## Saved model selection

Choose a model and reasoning level in QCodex with `/model`. Start a chat, send a message, let the conversation finish saving, then exit. From a fresh terminal run `qcodex resume` and select that chat. Check the footer before sending a new message. Repeat from the saved chat picker.

With **Use saved model and reasoning on resume** enabled, the selected conversation should recover its recorded settings. A new chat still uses the selected starting model. If the saved model or reasoning setting is unavailable, choose a starting model and turn the option off explicitly. Verify that opening a conversation leaves any goal idle and incurs no model charge.

On browser release `20fa10b5`, an ordinary R730 request created a WordCraft document, wrote its body first, and formatted the heading last. A separate signed browser downloaded the DOCX, checked all three paragraphs and bold formatting, reopened the file and confirmed it was unchanged. This ordinary request succeeded without assistance. The earlier multi-step goal lost the heading, so the revised guidance still needs its own live test.

## WordCraft on slow connections

QCodex waits for the original WordCraft window to finish opening. After 90 seconds the status tells you that the editor is still loading. You can keep using another workspace. Once the same editor is ready, QCodex can continue without opening a duplicate window or asking you to reconnect. Keep your original tab open.

Closing that editor, stopping the original request, switching the document or signing out ends the wait. A reported startup failure also ends it. A later manual retry starts independently. When an editor cannot report a network error you can still close its window. The outer native MCP client has a one-day backstop for the three services that can open WordCraft. Routine commands retain their original process deadlines. No inference, billing or worker configuration is involved.

### Reproduce the slow path

Delay the engine response for 96 seconds while creating a new document, and for more than two minutes when reopening a verified copy. Switch to another workspace during the delay. Look for one window, one matching command result, an active link to the right document and no focus change. Close the editor in a separate trial before readiness and check that no late edit runs. Also verify a failed startup, manual recovery and a fresh document replacing the old one.

The 20 December rehearsal with the previous viewer found a 90-second connection deadline and a separate two-minute wrapper deadline. Browser tests use a local copy of the engine with delayed delivery so production networking stays unchanged.

### Focus during startup

WordCraft keeps the embedded editor inactive until startup succeeds. A person typing in another workspace should stay in the same field while the editor initializes. Verify this by typing before and after readiness without clicking back in the field. Check both new documents and existing files.

A signed ARM64 browser test on the previous viewer completed a real R730 goal, saved a DOCX, reopened it and confirmed the three paragraphs and bold text against the saved XML. A cold resume kept the selected model without generating another reply. The editor loading checks use controlled network delays separately.

Concurrent typing still needs work. In a separate test a human edit changed the revision during a model turn. The editor rejected the subsequent commands until the agent refreshed its document list. The working copy on disk was unchanged and the model reported failure. Do not treat the single-author test as confirmation of collaborative editing.

### Read again after a human edit

When someone types in the linked WordCraft document, QCodex can request the updated contents with `get_text` or `inspect_document`. A successful read resets the agent cursor. The agent must reselect the intended text. The browser discards queued actions from the same model reply so they cannot use the new cursor.

If an attempted edit targeted an earlier revision, use `list_documents` to check the document, read it again and make a new selection. Check the resulting text before saving. Do not repeat an edit whose outcome is unknown.

For acceptance, type a note at the end of a test copy while the agent is working. Switch workspaces, then ask for one number to change. Check that the note, number, formatting and personal Undo history all survive. Close and reopen the saved copy and compare it with the original. Treat automated tests with simulated model output and tests of a live model as separate results.
