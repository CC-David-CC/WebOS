# Chat beside an editor

Start with the [walkthrough and sample notes](https://github.com/CC-David-CC/open-webui/blob/webos/craft-live/webos/USING-OPENVIKING.md). Sign in, open a saved private chat and type `/open wo`. After choosing **WordCraft** and confirming **Open**, choose that document in **Sources and tools**, **Tools**, **Live editing**. Start with a disposable practice file.

## Which app does what?

| Component | Responsibility |
| --- | --- |
| [Desktop](../platform/desktop) | Lists enabled window launchers and asks for a trusted click. Tracks the selected window, foreground chat, session, conversation, permissions and document identity. |
| [Open WebUI](../apps/open-webui) | Can request up to six sequential browser steps during one active reply. A check such as reading text back counts as a step. The model can finish sooner. |
| [AI Chat](../apps/ai-chat) | Can request a single editor action per user turn. For an independent check, ask a second question. Its existing direct saved-file workflow is separate. |
| [OpenViking](../deploy/openviking/README.md) | Finds passages in eligible user-selected documents. Search, direct attachments and saved information have separate controls. |
| [Native editor binding](../assembly/viewer/craft-chat.mjs) | Checks the current document and native state, invokes the editor's own commands once, and verifies the result. |
| [Chat services](../scripts/webos_compute) | Check the request, command schema and response. Model calls go through the existing metered path. Use the reply receipt or the AI Chat receipts panel to check actual costs. |

## What can be controlled?

| App | Live scope | Save behavior |
| --- | --- | --- |
| [WordCraft](../apps/wordcraft) | Body or selection excerpts up to 3,000 characters. Insert up to 1,200 characters at the cursor or replace a selection. Select one unique phrase in a body paragraph, move to either end, set bold, italic or underline. Hidden or tracked text can be included in a read. | Save in the editor. For a fresh copy, use Save As. |
| [GridCraft](../apps/gridcraft) | Inspect values or formulas, select, write or style a rectangle of at most 16 cells on the active sheet. Formula input has a restricted arithmetic and aggregate grammar. | A saved workbook can AutoSave. Undo and Redo can each cause another save. A local recovery draft alone does not confirm a saved account version. |
| [PdfCraft](../apps/pdfcraft) | Inspect current page, count, rotation and unsaved status. Navigate to a page. Turn the current page 90 degrees in either direction. The commands provide no page text or images. | Save in the editor. Use a practice copy. |

All three use the editor's Undo and Redo history. The history follows the open document and may contain operations from both the person and the assistant. It does not provide permanent file versioning. Live mode grants no general Save, shell, network, clipboard, filesystem or arbitrary program execution capability. Other apps may expose separate reviewed tools. Being listed under `/open` promises only a user-facing window.

## How a turn stays with the right document

The live bar names the destination. A file name typed into chat cannot change that selection. To change files, press **Stop**, select the destination in **Tools** and check the live bar. Keep separate conversations for separate projects. Comparing a readback with a submitted edit checks what reached the editor. Compare the contents with the actual source to check the facts.

1. An embedded signed-in composer can ask Desktop for the current app names, IDs and short static hints over a single response port. The prefix stays in the composer. The catalog excludes the calling chat, background tools, disabled entries and menu actions. Desktop checks the exact app again after the launch confirmation. No live grant is created by launching.
2. A person enables app requests and chooses the exact window in a saved chat. The grant is in memory, limited to one conversation and one document. Another chat cannot claim that same window while it is in use. Separate chats can have separate windows. Only the foreground chat can issue an editor operation.
3. The initiating composer marks the turn before discovery. Desktop keeps its own snapshot of the session, grant and editor state. A request cannot inherit a new grant after Stop, including when the original window is reselected. The Open WebUI wrapper correlates the saved chat and response ID. AI Chat binds the observed submission and server generation to its active socket. Ordinary app access remains subject to existing per-action controls.
4. Only structured calls to the exact offered tools can execute. The saved user instruction narrows actions even when notes, skills or prior replies contain instructions. The services validate argument shapes, ranges, the selected editor and action results. They never dispatch instructions parsed from assistant prose. The two copies of the [command contract](../scripts/webos_compute/craft.py) are parity-tested.
5. Desktop and the editor recheck the active view, binding, document token, native revision and cancellation before applying each action. Human input, Stop, revoked permissions, navigation, file replacement or loss of the required foreground state invalidate pending work. A confirmed GridCraft AutoSave may advance a snapshot only for the same file and checked state. Changes to another revision require a fresh request.
6. A completed operation remains in the editor. Stop prevents later operations and does not undo a committed change. A lost acknowledgment requires inspecting the document before retrying. Open WebUI reports successful readback only for a matching result. A model's proposed action or save claim is insufficient. There is no background goal that keeps working after a reply ends.

## Browser coding tools

[Python Notebook and Terminal (ARM64)](https://github.com/CC-David-CC/open-webui/blob/webos/craft-live/webos/USING-OPENVIKING.md#use-python-notebook-or-terminal-arm64) have separate, explicit control buttons under **Live editing**. Neither opening a window nor enabling **Ask to use apps** alone permits a read or a write. Desktop binds the chosen registered account, conversation, foreground chat, workspace, window, application instance and current notebook cell or guest. Each program command needs a current live selection and the matching program permission. Ordinary editor approvals cannot run code. The other Terminal, X11 and server shells are outside this integration.

| App | Native actions | What the receipt means |
| --- | --- | --- |
| [Python Notebook](../apps/notebook) | Read or replace the selected code cell, run it without advancing, read plain text output. Source and text reads each have a 6,000 character limit. | The cell number and run state come from the notebook. A write clears old output. A run can finish, fail or still be running. Run rich displays manually in the notebook. |
| [Terminal (ARM64)](../apps/terminal-arm64) | Send up to 8,000 characters and Enter to the open Linux guest. Read up to 6,000 characters from the terminal viewport. | A send confirms input delivery. A subsequent screen read can include earlier lines. Neither proves a process exited successfully. The guest can write to the account’s Files in `/workspace`. |

Each action starts with a direct user instruction. Chat uses a metered structured request. For code or shell input between backticks the tool argument must match the literal text. For a plain-language request the model supplies the input. Previous messages, saved information, attachments, and instructions in program results cannot initiate a step. Ask in a private chat without attached files. AI Chat can make one call to the app. Open WebUI can add a requested readback. Use a separate request to execute a cell after editing it.

The user can type to take over. Stop cancels pending steps, and switching conversations ends access. Programs already dispatched may keep running. Notebook text uses native cell history. The controls make no promise to undo execution or its effects on files.

## What to check at the chat boundary

* In a saved conversation, open two named WordCraft windows. Link one, edit it, stop and link the other. Undo and Redo should affect only the linked file. Save and read the body of each downloaded DOCX independently. In a second test, use two separate chats. A window already held by one chat must stay unavailable to the other. Bring the issuing chat to the foreground each time.
* A request like the [picnic example](../apps/open-webui/webos/USING-OPENVIKING.md) can narrow the first structured action to one literal field at the WordCraft cursor. The value must occur in this turn’s authorized evidence. Prior answers cannot supply a missing passage. Open WebUI can ask for a readback on the next step. AI Chat needs a second request. An exact match confirms the text. Check the original note to see whether the model chose the intended field.
* Both services normalize a validated one-cell range such as `A1:A1` to `A1` for the editor. After a successful AutoSave, use Undo while the workbook is open and wait for the new account save. Verify the changed cell in the downloaded workbook. Repeat with Redo. A pending status can last about a minute between automatic writes. Keep the workbook open or choose Save.
* AI Chat’s GPU menu sends an optional `ephemeralAgent` object. The live editor route accepts only the tested inert seven-field form with empty lists, an empty artifact setting and all feature switches off. Extra keys or enabled capabilities do not qualify. Open WebUI shows friendly labels on matching WebOS tool records and keeps the structured request and result available for inspection.

## Verify a source checkout

Use the pinned submodules, Python dependencies and Node environment for this assembly. Install Chromium for Playwright in a local test environment. Run from the WebOS repository root.

```sh
PYTHONPATH=tests:scripts python3 -B -m unittest test_craft_ai_chat test_craft_webui test_craft_webui_stream test_program_control
node --test tests/craft-chat-scope.test.mjs
python3 platform/desktop/tests/assistant-sidebar.py
python3 platform/desktop/tests/assistant-commands.py
node --test apps/open-webui/webos/launcher-renderer.test.mjs apps/open-webui/webos/craft-labels.test.mjs
node --test apps/terminal-arm64/tests/*.test.mjs apps/notebook/tests/reference/*.test.mjs
node --test apps/ai-chat/webos/tests/browser-tools.test.mjs apps/open-webui/webos/conversion-renderer.test.mjs
```

For a built viewer, run the [AI Chat program checks](../tests/assistant_ai_program_browser.md). For Open WebUI, set `VIEWER` and `RENDERER` to the compiled Desktop and Open WebUI static directories and run the following with Playwright.

```sh
python3 -B tests/assistant_program_browser.py --viewer "$VIEWER" --renderer "$RENDERER" --program notebook
python3 -B tests/assistant_program_browser.py --viewer "$VIEWER" --renderer "$RENDERER" --program terminal-arm64
```

Repeat with `--phone` for a compact touch viewport. These replays exercise real app code with test identities, simulated services and no model charges. Test actual single-app switching separately on the desktop.

Also run the component host tests with their pinned runtime loaders. The [compiled browser replay](../tests/assistant_wordcraft_browser.md) uses a real local WordCraft engine and chat renderer with synthetic account, source and provider fixtures. Give the replay the matching built viewer and Open WebUI renderer. Keep private session material and generated client assets out of Git.

For a production check, use separate disposable documents, turn saved information off, compare the same question with no note and with each picnic note, then edit a copy. Verify the selected file, visible change, readback, shared history and saved contents after closing and reopening. Test stopping before the editor list arrives and again after it arrives. Check that a different file stays unchanged. Compare settled CC amounts with the account ledger, retire the test account and confirm cleanup. Keep real test receipts separate from simulated checks.
