# Browser QCodex editor releases

## Overlapping inspections in browser QCodex

In an isolated two-terminal test, QCodex asked the same editor for two read-only results in one turn. The previous transport refused one lookup. The [updated client](https://github.com/CC-David-CC/webos-qcodex/blob/1e02122944d0be52568eac90230e95078f833d7c6c116ea99db30b36ea5e180b/docs/browser-qcodex-179.md) returned separate receipts for all four inspections across WordCraft and GridCraft. The test passed in one workspace and again in separate workspaces. Closing one terminal left the other able to read its spreadsheet. The requests used the ARM64 guest and a scripted provider.

A terminal can queue up to three read-only calls on the same connection for up to 12 seconds. A concurrent write receives a busy response. Tests covered changing connections, cancellation, expiry, duplicate calls and unconfirmed results. The signed runs below used the preceding client.

## Signed catalog viewer on 21 December 2026

[ksu.codes](https://ksu.codes/) · viewer `daa756588e8b` · ARM64 QCodex 0.179.0 · Qwen4 on R730

All five editors passed a signed task and a separate fresh-browser file check. Each test used synthetic data. We downloaded the results, inspected their contents independently and compared the files after reopening. No model requests were needed for the separate checks.

| Editor | Menu size | Requests | CC | Seconds | Verified outcome |
| --- | ---: | ---: | ---: | ---: | --- |
| WordCraft | 45 | 15 | 21,419 | 501 | The `/goal` finished with a bold title and two body paragraphs. The downloaded DOCX matched the visible text. |
| GridCraft | 48 | 22 | 32,111 | 763 | Changing B2 from 4 to 5 raised the total from $55.00 to $68.75. Three formulas and the cell formats survived. |
| DeckCraft | 52 | 23 | 20,778 | 621 | The second save was confirmed. Only the XML for slide 2 speaker notes changed in the 45-part PPTX. |
| PdfCraft | 253 | 12 | 7,627 | 582 | The agent reopened the exact copy it saved. Page 2 alone rotated 90°. The original PDF stayed byte-identical. |
| SolidCraft | 33 | 19 | 18,600 | 533 | The 80 × 50 mm plate stayed 8 mm thick. The 10 mm copy reopened separately. Volumes were 32,000 and 40,000 mm³. |

The menu sizes include 13 terminal functions. PdfCraft used the entire directory to check reuse across chats. The other four tests used focused menus. The [menu table](browser-qcodex-tools.md) also shows the 175-function PdfCraft option. The request counts include chat titles. Elapsed time covers each browser run through sign-out. The separate reopen is excluded. These are single observations and include different tasks and cache conditions.

### What still takes care

A PDF search overlapped another inspection and succeeded on retry. In DeckCraft an exploratory batch command failed and one inspection overlapped another. The agent recovered. The final save was confirmed and the downloaded file contained exactly the requested change. GridCraft reopened with the same file bytes a second time after a gateway request returned HTTP 403 during the first sign-out. The repeat sign-out was clean. The PDF passed a structural check and rendered on all three pages, though one reader warned about its cross-reference table. When an operation is uncertain, inspect the saved file before repeating a change.

### Directory coverage and speed

The signed launcher listed 182 apps. Seven provided MCP tools, including the five editors, Files and Weather. Desktop and Catalog supplied two additional services. The two-page inventory matched all 184 entries. That check used 4 requests and 9,301 CC. A separate comparison searched all 240 functions, checked a GridCraft schema and identified save operations in each editor. It used 10 requests and 79,521 CC. Earlier lab fixtures used a smaller launcher inventory.

A full-menu prompt took 368.7 seconds to process on its first request. The next request on the same worker reused 74,973 of 75,041 tokens, including conversation text. Prompt processing took 2.8 seconds. The full request took 75.7 seconds, including a 34.9-second checkpoint save. A new chat on that worker reused 67,736 of 70,845 tokens with the same menu. A later call spent 32.6 of 35.8 seconds saving state. Use a focused menu for ordinary editing.

See [catalog and cache checks](https://github.com/CC-David-CC/webos-qcodex/blob/d990c6ce3e3a3958632e51703424b61ece7c81297fe683827d387245e0d2d067/docs/browser-qcodex-179.md), [desktop discovery](https://github.com/CC-David-CC/desktop/blob/8ce4e332a32220481afa0c0bfe0de6b5e0229898/docs/browser-qcodex-179.md), [PDF copy verification](https://github.com/CC-David-CC/pdfcraft/blob/da54cac4480175364befe2aed1c590484a38eb49/docs/browser-qcodex-179.md) and [speaker note verification](https://github.com/CC-David-CC/deckcraft/blob/8f4f0ded2200fd1591b87f9dd2b4523058ea7e13/docs/browser-qcodex-179.md). The [build references](browser-qcodex-sources.md) identify the code used in these tests.

## Isolated catalog checks on 21 December 2026

Two Chromium runs each opened two native ARM64 QCodex terminals in one browser. One run used a single workspace. The second placed the terminals in separate workspaces. WordCraft typed text and read it back. GridCraft wrote different text into B3 and read the value after the WordCraft terminal closed. Both runs deliberately reused the same tool call IDs. Each produced two PostgreSQL chat threads and ten matching zero-cost receipts for scripted requests.

The candidate loaded 12 common app functions for ordinary chat, 32 for WordCraft and 35 for GridCraft. A directory comparison offered all 240 app functions plus 13 terminal functions. In a separate capacity test, 100 synthetic providers supplied 2,000 additional definitions as read-only reference data. The test compared every schema. No synthetic provider was installed on the service.

The PdfCraft checks reopened the exact saved copy while preserving the original window and rejected an intervening revision. DeckCraft confirmed a save after AutoSave without repeating the write and refused a changed file. GridCraft now accepts a one-cell read as either `B3` or `B3:B3`. The saved-goal test paused, reopened, stayed idle on Enter and `/goal`, then completed one turn on `/goal resume`. It recorded all 80 tokens across the two scripted turns.

The [component references](browser-qcodex-sources.md) identify this build. These are isolated checks. The signed results below belong to their listed editions.

## Earlier signed editor checks on 21 December 2026

The browser ran QCodex 0.179.0 in an ARM64 Linux guest with Qwen4 on R730. Each test used an isolated account, synthetic files and the regular signed service. The counts include title requests. Credits describe these runs only. Opening a saved file for a separate browser check made no model request.

| Editor | Viewer | Requests | CC | What survived a fresh browser |
| --- | --- | ---: | ---: | --- |
| WordCraft | `aee0e62e` | 15 | 15,707 | Bold title and separate paragraphs in the downloaded DOCX |
| GridCraft | `438735fd` | 38 | 35,416 | Two XLSX downloads with totals of 55.00 and 68.75. The revised workbook reopened. |
| DeckCraft | `44d8252d` | 22 | 26,670 | The two-slide PPTX had only the requested second note changed. The later Save returned an uncertain result. |
| PdfCraft | `44d8252d` | 13 | 45,109 | The copy had a 90 degree rotation only on page 2. The unchanged original stayed linked. Files reopened the copy separately. |
| SolidCraft | `44d8252d` | 20 | 27,314 | Original and copy reopened with dimensions of 80 × 50 × 8 and 80 × 50 × 10 mm and volumes of 32,000 and 40,000 mm³. |

The first two runs used earlier profiles on the same release line. The five-editor viewer exposed those editors as well. All 236 app declarations and 13 terminal declarations matched in the signed DeckCraft, PdfCraft and SolidCraft runs. The [browser change](https://github.com/CC-David-CC/webos-qcodex/commit/bdaf1f20dc67f981c8cf9005e5ef1b9abb65c3a85404e375b59053a0679414ab) handles large Responses events that repeat the complete menu. The attestation still requires a matching completed call before dispatch.

For a PDF copy, inspect the copy in Files without saving the original window. In DeckCraft, AutoSave may complete while the model is thinking. If Save is uncertain, inspect the notes and the downloaded file before retrying. These tests leave both confirmation paths open for improvement.

## Linux desktop checks

The native app server launched or connected to a visible Linux window for each editor. The desktop tests used scripted MCP requests, independent from the signed browser model runs. Each native server was tested separately. Configuring one app does not register the others.

| Native app guide | Desktop functions | Browser functions | Native check |
| --- | ---: | ---: | --- |
| [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/a6de87bc1fcc2012ad259b0f0c6dd8079bc0dba7/docs/browser-qcodex-179.md) | 20 | 20 | A visible Linux window received the text edit and saved a DOCX. |
| [GridCraft](https://github.com/CC-David-CC/gridcraft/blob/a21c05712240c7e2e2139aaeeefc18c00c5b410a/docs/browser-qcodex-179.md) | 23 | 23 | A visible Linux window received the cell edits and saved two XLSX files. |
| [DeckCraft](https://github.com/CC-David-CC/deckcraft/blob/1d4c91d86ab860c71001a024dcfb61c1923bf0df/docs/browser-qcodex-179.md) | 27 | 27 | A visible Linux window saved and reopened both presentations and their speaker notes. |
| [PdfCraft](https://github.com/CC-David-CC/pdfcraft/blob/76077d486a0c0ee8fb71869b949afa0a1172a33f/docs/browser-qcodex-179.md) | 233 | 150 | A visible Linux window saved a PDF and a copy. The desktop has a wider command set. |
| [SolidCraft](https://github.com/CC-David-CC/solidcraft/blob/1346b47ac333bac45882d8970d537ff1d48a6571/docs/browser-qcodex-179.md) | 23 | 8 | A Linux window opened on demand. The native check measured 32,000 and 40,000 mm³. |

The four document editors also handled a 34-second delay before another command. The desktop changes refresh idle connections before sending a command. The controlled window skips the startup update prompt. SolidCraft has a separate launch option. Its focused checks passed. Existing workspace failures in action, naming, quarantine and compact layout tests also occurred on its base revision.

## Follow the workbook and presentation checks

Keep the [workbook release checks](browser-qcodex-179-review.md#gridcraft-workbook-review) and [full tool list](browser-qcodex-tools.md) alongside the signed results. Preserve the previous bundle and its native resources for open tabs during an upgrade.

## Signed results on 20 December 2026

Viewer `e0108600` passed the joint edit that failed on `e53b1849`. In two independent R730 tests, the person typed a note during a model turn, changed workspaces and returned. QCodex changed one number and saved the copy. Ctrl+Z removed only the person’s note and Ctrl+Y restored it. Fresh downloads, direct inspection of the DOCX XML and reopened documents confirmed the bold title and all four paragraphs. One test on Intel UHD 620 cost 4,893 CC. Another on RTX 3070 cost 9,717 CC. The graphics adapters rendered the editors in the browser.

A separate software-rendered test covered window controls, reconnecting and focus without generation. A later signed test detected an existing filename before writing, preserved the draft and saved under a new name on a second instruction. Esc stopped a read-only reply before any editor action. Interrupting an actual write and encountering a new file at the instant of saving remain separate checks.

Read the [example prompts and results](browser-qcodex.md), the [current and reviewed app functions](browser-qcodex-tools.md) and the [source record](browser-qcodex-sources.md). See the component guides for [Browser QCodex](https://github.com/CC-David-CC/webos-qcodex/blob/bdaf1f20dc67f981c8cf9005e5ef1b9abb65c3a85404e375b59053a0679414ab/docs/browser-qcodex-179.md), [Desktop](https://github.com/CC-David-CC/desktop/blob/4c0513fc2aa65f7a539b4323a76184e9da2ff8f4/docs/browser-qcodex-179.md) and [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/a6de87bc1fcc2012ad259b0f0c6dd8079bc0dba7/docs/browser-qcodex-179.md). Use the [release checklist](browser-qcodex-release-checklist.md) after each batch.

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
