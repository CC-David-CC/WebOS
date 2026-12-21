# Browser qcodex 0.179 source review

## WordCraft selection and desktop coverage

[Viewer `91fb2f8d9600`](browser-qcodex-sources.md) changed only the WordCraft engine among the nine editors. The agent can apply a paragraph style and inspect formatting at its own selection. An empty window can return an empty document list. A scripted check kept separate selections for the human and the agent. A signed goal then saved and checked a three-paragraph document. Read the [result and tool-use limits](QCODEX-EDITOR-RELEASES.md#wordcraft-formatting-on-21-december-2026).

Linux checks used native QCodex with one app per disposable profile. The [five workflows](QCODEX-EDITOR-RELEASES.md#linux-desktop-checks-with-qcodex) cover visible windows, original files and saved copies. The browser and Linux use the same MCP names with different transports. [Compare their tool lists](browser-qcodex-tools.md#how-the-five-linux-tool-lists-compare).

## Signed graphics and drawing checks on 21 December 2026

Viewer `91fb2f8d9600` exposes all nine editor groups. [The live results](QCODEX-EDITOR-RELEASES.md) cover representative tasks across successive editions. Use [the media and CAD guide](browser-qcodex-media-cad.md) for the verified formats and [the directory](browser-qcodex-tools.md) for current menu sizes. The earlier component tests below retain their original scope.

## Shared catalog and two terminals

Use the [shared app directory](https://github.com/CC-David-CC/webos-qcodex/blob/96e450b1f118459015ba2bdc2794a6f13e2a96a21e80d2a6d7b4785df61de6d6/docs/browser-qcodex-179.md) in browser QCodex. Ask **Which apps can edit this document?** or **Compare all available app tools.** Each terminal sees the tools for its current task and keeps its own editor connection. Two terminals can work in parallel on different apps. Files still belong to the signed-in account.

[See the verification record](QCODEX-EDITOR-RELEASES.md).

## Signed catalog checks on 21 December 2026

Viewer `daa756588e8b` passed five signed editor tasks and a fresh read of each result. A separate two-page query matched every app and service in the signed directory. See [the results](QCODEX-EDITOR-RELEASES.md) for the menu sizes, exact checks, retries and charges.

## Earlier signed five-editor checks on 21 December 2026

Use the [signed release record](QCODEX-EDITOR-RELEASES.md) for current results, request counts, desktop coverage and confirmation gaps. Viewer `44d8252d` exposed eight app namespaces. The sections below retain the earlier isolated tests and build details.

## Evidence on 20 December 2026

The [WebOS status and guides](browser-qcodex.md) link the [component revisions](browser-qcodex-sources.md) and [MCP inventory](browser-qcodex-tools.md). Signed viewer `e0108600` used [Browser QCodex](https://github.com/CC-David-CC/webos-qcodex/blob/96e450b1f118459015ba2bdc2794a6f13e2a96a21e80d2a6d7b4785df61de6d6/docs/browser-qcodex-179.md), [Native QCodex](https://github.com/CC-David-CC/codex/blob/27faccc57ef346b32f8d7c526af4d10a99d31f8f/docs/browser-qcodex-179.md) at `3e0f7999`, and a 383,651,840-byte guest disk with digest `bf9bcefb`. The model received 28 app functions. The reviews below include work beyond that editor profile.

The signed service keeps revisions of goal state in PostgreSQL for the selected chat. After a restart, check status with `/goal`. A paused goal waits for `/goal resume`. In a signed recovery test a confirmed pause survived a late result. Fresh sessions reopened the same goal, one explicit resume continued it, and a confirmed clear left it absent on the next restart. Inspecting status left the chat idle.

The [WordCraft test results](QCODEX-EDITOR-RELEASES.md) include joint typing, personal Undo and Redo, direct file inspection and a fresh reopen. Use the [release checklist](browser-qcodex-release-checklist.md) to record the next set of results.

## Earlier guest build

The first review paired Desktop and the signed browser adapter with the
[QCodex guest recipe](https://github.com/CC-David-CC/webos-qcodex/blob/d165bba2564499231ce445f161ff0333b7a122e8b640d55921dcea61d619e265/guest/GUEST.md)
and the [0.179.0 native source](https://github.com/CC-David-CC/codex/tree/b3aa7ab058be7d3a3b7978c421dcc4cd25954d67).
The browser builds its own Linux image on top of Terminal ARM64. It
uses the signed-in account for Files and for billable model requests.

The first disk was 383,524,864 bytes with SHA-256
`d44e74c50a64e1055b8b08d7061922a63a33e2feefea5a30cad0dd96ec2c4262`.
The hosted source includes both locks, the build recipe and tests.
Build the disk separately and verify it before assembling the viewer.
The runtime reads the disk in 512 KiB pieces. Files and saved chats
keep their own writable mounts. Review the matching browser, signed
service, recovery and backward compatibility before any live switch.

## What to check

- Follow [the MCP naming standard](mcp-tools.md). The Desktop namespace
  exposes list_apps, list_windows, launch_app, focus_window and
  arrange_window. Re-list windows after rearranging them. A focus change
  must never move an edit to another document.
- With two same-name files, wait for a choice. Enter a full displayed
  path in the current or restored conversation. Check that Files opens
  exactly that document once. Replace a file or change the account before
  opening and verify refusal. A previous message or an automatic goal turn
  cannot stand in for a new human submission.
- A goal waiting on Files needs the matching native client. Confirm that
  it asks once and waits without additional paid turns. Verify the first
  answer after reopening the chat and after an interrupted request.
- Exercise each model. The signed gateway leaves ordinary output limits
  unset. The prompt and reply share a 400,000-token context. The actual
  worker grant accounts for input, processing overhead and available CC.
  Check automatic naming separately with a strict JSON response, no
  tools and a ceiling of 512 output tokens. Reopening a named chat must
  preserve its name without another title charge.
- Verify that a saved conversation, a user rename, a manual edit and
  keyboard input survive the corresponding workflow. Reconcile every
  generation with a single settled receipt. Include cancellation and
  concurrent requests.

## Earlier scripted rehearsal

Two independent disk assemblies matched. In a sandboxed Chromium tab
the ARM64 shell created a temporary file in Documents during startup.
The browser Files adapter read the exact contents. The terminal then
opened QCodex, saved an ordinary exchange and completed a `/goal` in
the same chat. After `/exit` Bash appended to the file and read it back.

A fresh browser resumed the selected chat and kept its messages.
Opening the chat, checking status and canceling a draft caused no model
requests. The old goal did not restart and its completed status did not
reappear in the new VM. A new goal and a following ordinary reply saved
in that same conversation. The two browsers used temporary storage, a
scripted model and seven simulated receipts. The 183 app tests passed.

With simulated cold downloads and cache reuse, the shell was available
after 7 seconds on a 50 Mbps connection with 60 ms latency. QCodex was
ready after about 57 seconds. At 20 Mbps and 80 ms the corresponding
times were 12 and 97 seconds. These are single trials. Repeat on physical
devices and verify real account storage, model choices, credits and
recovery before rollout.

## Choosing a place or file

With a current list on screen, type a number, “the second one”, a full
place label or a complete path. The buttons and chat use the same order.
A Weather button previews the forecast without replying in chat.

A numbered reply applies once to the last matching question in this
chat for up to two minutes. The browser checks the turn, tool result,
list and proposed target before acting. A different listed target
keeps the chat waiting. Reply with the exact label or full path.
If the list is missing, stale or from a previous session, ask for
a new list or name the target in full.

In Chromium, the ARM64 guest selected the second Portland by number
or label. For duplicate filenames, only the requested path opened.
When the model proposed another listed choice, both tools waited for
clarification without fetching a forecast or opening the wrong file.
The tests used scripted providers and simulated final app operations.
Signed live checks, actual billing and fresh device timing remain open.

## Follow-up for file choices and Weather

- Try to submit a saved chat while qcodex is still starting. A rejected
  key must not count as input. Submit again when the prompt is ready.
- Type one full file path. Try a different filename from the model, remove
  a same-name sibling, then retry with a new goal turn. Check that no other
  editor connects. A deliberate new request may start a new search.
- Ask for the forecast for Portland. When multiple places are offered,
  the browser marks only the matching visible choices with
  `ksu.codes/awaitUserInput` set to `weather-place-v1` in the MCP result
  metadata. The matching native client should wait for a human reply.
  Selecting a forecast in the browser sends no chat message.
- Confirm the chosen file or city, cancellation, the next human turn and
  the cost of each request with the matching signed ARM64 build. Offline
  browser tests use controlled editor callbacks and synthetic replies.

## Cancelling a request and identifying chat titles

Cancel a Weather or Files command just as the buttons appear, and during
the reply to the terminal. The buttons from the cancelled call should go
away. A new list with identical names must remain usable. After a
successful handoff, the next model request must leave those choices in
place. A click alone sends no chat message.

The signed gateway and browser check the same title schema. Make sure a
title can arrive before or after a file choice without changing its
target. Check that a malformed title format cannot be counted as a
background title. A normal request without an explicit output budget
should keep that field absent. The signed service caps recognized
background titles at 512 tokens.

## Returning to a saved question

When an unfinished goal was waiting for a file or place, the terminal
can remind the person what to type. The reminder uses the ordinary
status area. It does not resume a goal, run a tool or restore a previous
choice. No answer, path, place, target ID or permission is included.
The guest still receives the selected chat ID and name.

The browser checks the saved revision and the latest completed goal
turn for matching tool, result and completion records. The only recognized
wait markers are `document-location-v1` and `weather-place-v1`. Ambiguous
or unfamiliar histories can open without a reminder. Answering, replacing,
clearing or pausing the goal retires the earlier question.

The display checks used synthetic histories and a simulated terminal
process at desktop and phone widths. The signed ARM64 workflow still
needs an end-to-end check. This display change alone cannot prevent a
model from proposing the wrong place or treating a short folder name
as a new search. Keep fresh target validation separate.

## Answering a question after reopening a conversation

For a file choice, enter one complete displayed path. A short folder
name can refresh a list of matching locations after a restart. It cannot
silently choose whichever duplicate remains. For Weather, enter one place
and region exactly as displayed. A substituted place, guessed region,
different filename or second automatic attempt can be refused. A person
can still use the visible controls or enter another request.

The browser checks newly appended records after a trusted submission.
A typed answer must belong to a matching user turn, with context, a
user text item and a completed user message. A separate new goal can
retire a previous restriction only after a fresh goal instruction, active
update, matching goal turn, context and final objective and harness
message pair. Starting that goal cannot grant a file selection. No past
suggestion, server permission or guest selection response changes.

The comparison covers literal answers and a limited set of direct
English requests. It cannot interpret arbitrary natural language. Test
both a new goal and an answer before relying on a new CLI version.
Use the real client profile, including its 35-character title schema.
A shortened recording containing only the final context message is
insufficient evidence of a new goal.

The browser replay used Chromium at 1366 and 390 pixels, with simulated
terminal and service responses. It exercised rejected substitutions,
duplicate handling, expiry and new goals. A synthetic Weather callback
also changed its own caption on an account swap without a render. Verify
the Weather handler independently before release. This review includes
no Weather build, guest image, server change or production activation.

## Weather requests during an account change

A forecast can return while its window is still visible but the original
account is no longer active. Weather now checks whether its mounted view
still belongs to the same session and owner. It checks again after place
searches and forecast responses and before changing the displayed place.
A late response cannot authorize a new lookup or apply a stale choice.
The check reads the view lifetime without starting a file operation.
The existing cancellation signal still applies in standalone mounts.

Rehearsal used the original and updated browser builds with local
responses, including an expired session, a replacement session and a
new request after recovery. Guest, saved locations and standalone views
were checked separately. This review keeps the Weather service, model
routes and account settings unchanged.

## Opening a document by name

If a person asks to open Field Brief.docx and the agent supplies a full
path, Desktop looks up every file with the exact name first. A unique
match can open when the path and any named folder agree. If there are two
copies, the person still chooses a location. A guessed path cannot
resolve the choice.

If the chosen copy changes before it opens, Desktop refuses that request.
The next identified turn in the same thread and workspace can refresh
the list once within two minutes. This requires another inventory check
and at least two matches. The old selection cannot open the remaining
file when its sibling disappears. Stop, an account change or a new
conversation retires the choice.

The browser regression uses synthetic files and covers a mismatched
folder, duplicates, an identical-byte replacement, a missing turn and a
deleted copy. This change leaves the Files search, editor and relay
protocols unchanged.

## WordCraft browser writer

This review wires the native 20-tool catalog into the browser QCodex
client, signed relay and linked WordCraft window. It keeps the naming
rules in [MCP tools](mcp-tools.md). For example, a grouped call has
namespace `mcp__wordcraft` and name `save_document`. The browser
matches `mcp__wordcraft__save_document` to that call. The Files and
WordCraft versions of `open_document` retain distinct namespaces.
Existing shell controls remain available for compatibility.

1. Build the pinned WordCraft web app, including `wordcraft/mcp-tools.json`.
   Compare the exact catalog digest with both the browser and signed
   service. Run the [relay and integration checks](https://github.com/CC-David-CC/webos-qcodex/blob/de18716d6ec49d66dcc00c91184d7ac40e89d58c1914970efd3f06015f979597/server/README.md).
2. Build the viewer with the pinned Desktop, QCodex and WordCraft host.
   Run `node --test tests/craft-chat-scope.test.mjs tests/wordcraft-mcp-save.test.mjs`
   from the parent and the Desktop browser test from its repository.
3. Check the bold Team Update example in the qcodex README. Edit alongside
   the agent, change workspaces and cancel an edit. After a conflict,
   require a fresh read. Verify the human note, order counts and heading
   independently in the downloaded DOCX. Check the original remains intact
   when making a copy.
4. A successful Save As must identify the exact adopted file. Keep the
   old writer separate from its new destination. Verify the existing
   revision again on the next write. On a missing receipt, inspect the
   file before retrying.

The first rehearsal used a scripted provider and temporary storage.
Signed ARM64 tests with R730 on `e0108600` subsequently passed the joint
edit and verified the saved DOCX and ledger entries. See [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/a6de87bc1fcc2012ad259b0f0c6dd8079bc0dba7/docs/browser-qcodex-179.md)
for controls and the remaining tests. The published app list for this
edition includes WordCraft as its only linked editor. The following
editor reviews describe isolated work unless a dated result says otherwise.

## GridCraft workbook review

**21 December 2026 · Signed workbook profile `438735fd`.** Use a new name for each workbook. In a linked workbook, a person can select another cell while the agent works on an explicitly named range. If input arrives during the Files revision check, the browser refuses that pending command and keeps the link. Ask QCodex to read the current cells before deciding what to do next. A stale command cannot replay itself.

The packaged desktop and 390-pixel touch simulation each exercised all 23 GridCraft tools, including the PNG export. Each ran 126 scripted requests with 117 matched calls and nine refused or cancelled requests. Eleven of the matched calls deliberately exercised error replies. Eight writes matched eight receipts. Independent ZIP and XML checks confirmed numeric inputs, currency, a 10% tax rate, three formulas, $55.00 for four items and $68.75 for five. The original bytes stayed unchanged. Separate keyboard tests covered typing during a delayed file check, refreshing, undo, redo and reopening. The 20 WordCraft tools passed again under this profile. These were software-rendered checks. Physical touch hardware and signed GridCraft requests are still untested in this report.

After assembling the viewer, keep the complete native directory in `gridcraft/<receipt-sha256>/` and the identical tool catalog at `gridcraft/mcp-tools.json`. The loader uses the edition-specific HTML and its relative JS, WebAssembly and notices. The package verifier checks every payload against the receipt and counts the additional 16,345 catalog bytes toward the 64 MiB limit. This engine and the extra catalog total 60,981,137 bytes. Keep the former paths available for existing tabs during an upgrade. The versioned directory and the catalog are public build artifacts. Never include a user workbook in the viewer.

Run `python3 -m unittest discover -s tests -p test_gridcraft_edition.py` and `node --test tests/wordcraft-mcp-save.test.mjs tests/craft-chat-scope.test.mjs`. The app profile in this check contains exactly `wordcraft` and `gridcraft` in `qcodexEditors`. An independent ARM64 client with a scripted provider advertised the five app namespaces four times across two browser processes. A native title request carried no app tools. The production viewer recorded above still uses the WordCraft-only editor profile.

Group 4a adds GridCraft to the shared browser terminal writer. Use
`apps/gridcraft` at `7bda03514eb8eebcc304d9a13e858aec7b733ba4`, its
packaged `gridcraft/mcp-tools.json`, and the Desktop and qcodex
revisions in this tree. For a clean build, use the shared
`assembly/viewer/craft-chat.mjs` in both wrappers. This incremental
candidate rebuilds GridCraft only. The input guard is specific to its
writer. It retains the previous WordCraft bundle and rechecks it with
the new profile. Verify both generated Python catalogs in the signed
service. Keep the existing WordCraft pin and all other applications.

For this pin, run the [GridCraft browser build](https://github.com/CC-David-CC/gridcraft/blob/7bda03514eb8eebcc304d9a13e858aec7b733ba4/webos/README.md)
with `--profile release`. Keep the pinned fonts, notices and MCP catalog.
The release removes the optional WebAssembly name section. Stack traces
can show function numbers. Keep a local development build for debugging.
The complete GridCraft directory, including the receipt, must be smaller
than 64 MiB. Pass that directory to the viewer with `--gridcraft-site`.

On a narrow screen select the total in a partially visible column.
The grid should bring the full amount into view after an ordinary tap
or click. Save at once, close and reopen. The full total should still
be visible. Narrow the window and recheck. Panning away should not
bring the selection back. Check that a range stays selected
when extended and that tapping a link still follows it. Merged cells,
oversized columns and Page Layout keep their existing scrolling behavior.

The 23 entries use `mcp__gridcraft__<tool>`. The browser checks the
completed operation against the linked editor. A cancelled command
cannot clear a later listing. Saving under another name retires the
prior link. A lost confirmation requires checking the actual file.
The legacy Bash shortcuts remain separate from model actions.

For the invoice test in the [qcodex guide](https://github.com/CC-David-CC/webos-qcodex/blob/webos/browser-179-gridcraft/README.md), save
the copy before editing because AutoSave can update a named workbook.
Reopen both XLSX files and inspect three distinct formulas, numeric
cells, currency and percentage formats, and a human note. Four items
give $55.00 and five give $68.75. Check that the original bytes are
unchanged. The isolated browser and simulated model exercise different
parts of this path. Live signed ARM64 requests, billing and user-directed
model behavior require separate checks.

## DeckCraft presentation review

Group 4b pairs [DeckCraft](https://github.com/CC-David-CC/deckcraft/tree/18383575364c66b197c524d1d3d98cf13eb9e618)
with the browser terminal. The review includes Desktop, Files and
qcodex changes. Package the DeckCraft wrapper using the matching
account and editor bridges. Package the terminal with the Files
descriptor and the 27-entry presentation registry. Keep the WordCraft
and GridCraft registries and include all three generated Python catalogs
in the signed service.

Use the [hosted release recipe](https://github.com/CC-David-CC/deckcraft/blob/18383575364c66b197c524d1d3d98cf13eb9e618/webos/INTEGRATION.md)
in `apps/deckcraft/webos/build.py` with `--profile release`. Pass its
output to `--deckcraft-site`. The older `scripts/build_deckcraft.py`
belongs to the earlier migration. Check the release receipt for
`tools.buildConfiguration.speakerNotes` and compare the packaged
`mcp-tools.json` with the signed tool catalog.
The release applies the speaker notes change in an isolated build. It
keeps all 27 presentation tools and the fonts. It strips the optional
WebAssembly name section, so keep development symbols for debugging.
The 73 payload files total 44,738,132 bytes. The entire directory
including the build receipt must be below 64 MiB.

At 390 pixels wide, edit the second slide’s notes until the fifth line
comes into view. Use Ctrl+Home, then Ctrl+End. Scroll back to read the
earlier lines and check that the screen stays where you left it.
Save the copy, close and reopen. Compare the text and notes on both
slides and check the original separately.

The scripted test used synthetic files. It exercised all 27 commands
and both a successful save and a save interrupted by a human edit.
The narrow window checks used Chromium on Intel UHD 620 and SwiftShader.
The signed ARM64 session also edited and saved speaker notes. Physical phones need separate checks.

A ready DeckCraft window can be linked by its ID. Both the window list
and the link action check readiness. This app uses a private writer and
has no generic editing aliases. The browser checks completed calls
against the linked document. A cancelled operation confers no authority
on a later one. Use DeckCraft's history menu for Separate or Shared
history. The targeted undo tool requires a fresh matching human edit ID.

Follow the [two-slide task](https://github.com/CC-David-CC/webos-qcodex/blob/webos/browser-179-deckcraft/README.md).
Verify the reopened PPTX slide order, visible text, speaker notes and
the original file. Check a human edit while the agent is on the other
slide, plus stale selection and interrupted saves. Keep separate records
for a scripted browser test, a CLI declaration under emulation and a
real signed-in ARM64 session. Check the saved file directly after AutoSave.

## PdfCraft browser review

Group 5 pins [PdfCraft](https://github.com/CC-David-CC/pdfcraft/tree/59374100c14f22543ca8e5d08d63dacad339df72)
and its 150 browser commands. Package the terminal, Desktop and PdfCraft
wrapper with the same editor and account bridges. The signed service
needs all four generated catalogs. Check the packaged PDF registry
against SHA-256 `1097a4c209a1b416ee9e8aa8d000076cf2a9b78b35de4e035cf33d31a086b15d`.

Use the [PdfCraft build instructions](https://github.com/CC-David-CC/pdfcraft/blob/59374100c14f22543ca8e5d08d63dacad339df72/webos/README.md)
and run `webos/build.py` with the pinned inputs and `--profile release`.
Supply the resulting site to `scripts/build_viewer.mjs` with
`--pdfcraft-site`. Check the editor and OCR worker together. Keep
compiler paths and debugging symbols out of the distributed files.

Check Ctrl+F and type immediately. Correct a typo with Backspace.
Press Ctrl+K and start typing before the next frame, including a capital
letter entered with Shift. Verify the entire query. At phone width
open Find from the magnifier and verify the match on the page. After a
manual page turn, request a fresh inspection. The editor allows up to
1.5 seconds for the view to catch up before reporting it as pending.

The optimized [editor and OCR worker](https://github.com/CC-David-CC/pdfcraft/tree/4adb784f7fc7452db06e5fd55eac0bcc08bd1588)
come from an earlier commit on this branch. The engine receipt
starts with `800b1a5b1410`. The wrapper and tests are the only later
changes. Keep the two revisions distinct in release evidence.

On a narrow screen, switch Undo between Separate and Shared while a
linked editor is open. Immediately ask for `doc_inspect`. After manual
input the wrapper checks the linked document’s current revision before
sending that inspection. The native check computes page geometry
locally, which can add latency on large files. A further edit can still
invalidate the operation. Report the refusal and inspect the document
afresh before any edit. Never repeat an unconfirmed edit or save.

Try rotating a page by hand while qcodex is still linked. A stale
second rotation should be refused. Keep the human edit and check that
the same document remains listed. While the rotation dialog is open,
finish or cancel it first. Once confirmed, an explicit inspection can
wait up to 1.5 seconds for the angle and revision to be verified.
Edits and exports cannot wait in the background to run later.

Try asking qcodex to find “Violet Orchard 427” in a three-page PDF,
show the matching page, rotate page 2 clockwise by 90 degrees and
save a separate copy. Verify the original bytes and reopen the copy
from Files. Check page count, rendered pages, rotation and extracted
text independently.

The person and qcodex share the current page. The editor keeps its
original binding after `mcp__pdfcraft__doc_save_copy`. Only an acknowledged
copy can trigger the folder refresh. Each Files view checks the account
and reloads its own directory. If a receipt is lost, inspect Files
before retrying. In Separate history a targeted human undo needs the
latest inspected edit ID. The assistant instructions require an explicit
request for that action.

The isolated checks use a real PdfCraft browser engine, a scripted tool
driver and temporary account storage. The signed service replay verifies
names and result pairing independently. Live guest startup, natural
language selection, billing and production rollout remain separate checks.

## SolidCraft browser review

Use the component pins from this WebOS tree. For the original integration,
see `webos/browser-179-solidcraft`. Rebuild the editor with the native
account dispatcher and put its eight-tool registry next to the browser
engine. The registry SHA-256 is
`78e7e80c2b9ec8fb28f774b4e620437104fd487ba3dcaa1656b6d351eb07cf1d`.
Deploying only the terminal would leave the account editor unable to
execute these commands.

The visible window, Files and qcodex share the same design. Ask qcodex
to create an 80 × 50 mm XY sketch, extrude it 8 mm and save it. Reopen
the file, change the extrusion to 10 mm and save a separate copy. Confirm
one closed solid in each, with volumes of 32,000 and 40,000 mm³. Check
each axis and the sketch plane as well as the volume.

The terminal writer receives one scoped operation at a time. Save
confirmation requires a matching account receipt and native adoption.
The current writer ends after confirmation. An intervening human edit
requires a fresh inspection. In shared history, Undo may affect
another participant's work. The assistant instructions require an
explicit user request to undo.

The isolated checks above preceded the signed two-part test. See the
[verified dimensions and credit record](QCODEX-EDITOR-RELEASES.md).

The account save callback also refreshes open Files views under the
same signed-in owner. A manual blank design acquires its account
identity when its editor connects. Merely opening or restoring a file
does not send a folder update.

## SolidCraft links, views and account files

Use the [matched editor source](https://github.com/CC-David-CC/solidcraft/tree/389d8aee346318c184c3e7e2857f15549fece8f3)
with this revision of `assembly/viewer/craft-chat.mjs`. Build the account
editor and its wrapper together. The native command names and catalog
remain unchanged. Run the app tests in `webos/chat-editor.test.mjs` and
the parent tests in `tests/craft-chat-scope.test.mjs` and
`tests/solidcraft-command-lifetime.test.mjs`. Supply the shared account
storage, chat and application modules and generated tools to the app tests.

In a fresh narrow account window tap New Sketch and choose XY. The plane
picker starts below the origin and the two side panels start collapsed.
The XY and XZ faces overlap in perspective. Select the exposed XY region,
then check that Z points out of the screen. Draw a rectangle, enter its
dimensions, finish the sketch and extrude it. Tap the four-corner Fit
control to frame a manual view. Changing the orientation by hand preserves
the current zoom. A linked request for front or isometric view in a narrow
window frames the part for the available area. Rotate the phone and check
that reopening the original still shows the full plate.

Run separate checks for Escape in the canvas, a command interruption
and closing the link. Cancel a command while Files is verifying the part.
A cancelled edit cannot run later. Enter a different dimension while an
agent edit is waiting. A stale command must leave the human edit intact.
Inspect the same design afresh before making another change. Closing the
link still requires reopening it. If a save was already sent and its
outcome is unknown, check the file and the active design before continuing.

In Chromium at a 390 × 844 viewport with software rendering, touch plus
keyboard input and a scripted agent each saved an 8 mm plate and a separate
10 mm copy and verified both sets of bytes after reopening. The check used
an in-memory account adapter. It did not measure a physical phone, a
production model or real credit charges.

## Reading notes and saved paths on a phone

[DeckCraft 1aeace5c](https://github.com/CC-David-CC/deckcraft/commit/1aeace5ce8e9a15eacbc111fb9404d27e8436728)
updates the editor and browser wrapper. Rebuild both together. A
wrapper update alone leaves the old Undo menu and notice placement
in the native editor. Use the pinned compiler and offline inputs in
the app's build instructions. Check the resulting component for local
source paths before packaging. The 27 presentation tools are unchanged.

At 390 pixels wide, open the notes under the first slide. A missing-font
notice should leave the notes readable. After the first named save,
use Undo to switch between Shared and Separate history. The control
should appear once with no warning. Check that the status line shows
the saved path. For a long name, use touch or focus the status and
scroll to read the end. Reopen the presentation to check the order
and speaker notes of both slides. Confirm the original stayed intact
when saving a copy.

## PdfCraft page messages

[PdfCraft 211c9a04](https://github.com/CC-David-CC/pdfcraft/commit/211c9a04e6dd485ac22797e2ad260b54d5cd4ddd)
ties each confirmation to the current document, revision and page.
Use the same PDF engine and tool catalog. Rotate page 2 of a three-page
copy to the right. Undo before the five-second message expires and
check that the page returns to its original orientation and the old
confirmation clears. Redo, export and reopen the copy. Only the
second page should have changed. The original must still have its
original bytes. Repeat after navigating away and back. Check that
save status and error messages remain independent of the timer.

Both follow-ups require the same browser, signed service and ARM64
release checks as the original review.

## Audio conversion through Files

The current Files group adds `convert_audio` alongside `open_document`.
The fully qualified operation name is `mcp__files__convert_audio`.
The model supplies one exact `/workspace/` source path and a new filename
in that folder. The command supports 16-bit WAV and FLAC in either
direction. Requesting a new file keeps an existing recording intact.
The browser loads the existing FFmpeg worker. No conversion runs on
the inference server.

Use the [two recording requests](https://github.com/CC-David-CC/webos-qcodex/blob/webos/browser-179-audio/README.md#convert-a-short-recording-in-the-browser).
Compare the original and decoded samples, duration and channel count.
Try the same destination twice. Keep both originals and report the
second attempt as refused. Switch workspaces during conversion, then
check that the intended Files folder refreshes. Interrupt one operation,
withdraw a running session and replace the recording during a separate
conversion. A save with an uncertain outcome requires checking Files
before retrying.

The signed relay accepts the previous Files listing during migration.
The new browser requires the matching Desktop, Files import, terminal
package and relay. The standalone Files controls and other clients'
review dialogs retain their current behavior. A scripted provider
test does not verify live model selection or billing.

## Linked PhotoCraft editor

See [PhotoCraft account MCP](photocraft-account-mcp.md) for the native registry, paired browser and signed declarations, linked document operations and regression checks. The standalone copy path remains available in the same namespace.

## PhotoCraft horizontal PNG copies

The browser registers `mcp__photocraft__flip_copy` with the signed relay.
It accepts a full PNG workspace path and a distinct filename in the
same folder. Use a request such as the following.

> Flip /workspace/Pictures/Quad.png horizontally and save as Copy.png.

The model chooses the tool. A fresh input check constrains both paths.
Desktop creates an independent window in the original workspace.
PhotoCraft checks the live account, document and revision immediately
before each operation. It runs the native canvas flip and exports a
full-size PNG. Files compares the decoded pixels, creates one new file,
and checks the persisted bytes and revision. No image crosses the
model boundary. The editable project stays separate from the PNG.

In the review, browser Quick Export and the scripted tool produced
the same 96 × 64 image. All 6,144 pixels matched after reopening.
The tests covered software rendering in desktop and emulated mobile
Chromium. A second request with an occupied destination was refused.
Changing workspaces preserved the target. Cancelling between operations
stopped export. Owner changes and window closure stopped the handoff.
The test used a local model fixture and temporary storage. It does not
establish signed live ARM64 use, physical phone performance or CC settlement.

The viewer requires matching PhotoCraft, Files, qcodex, Desktop and signed relay revisions. A later signed test saved a two-layer project and matching PNG. A device request failure during startup now triggers a single WebGL2 retry before the editor is ready. The failure was forced in isolation. The signed check confirmed file persistence.

## VectorCraft horizontal SVG copies

> Flip /workspace/Pictures/Flag.svg horizontally and save as Copy.svg.

The browser registers `mcp__vectorcraft__flip_copy`. A fresh request
must match both filenames. The signed relay keeps the namespace separate
from PhotoCraft’s PNG operation. Files checks source identity, rebuilds
accepted geometry and gives VectorCraft an independent editable drawing.
The editor reflects the drawing about the full artboard. It verifies the
document and revision before editing and again before exporting. Files
checks the rectangle count and all pixels, creates a separate SVG and
verifies it by reading the new revision. Undo in the editor affects
only the draft.

Use simple drawings of up to 128 solid rectangles on an integer
artboard. Files accepts the editor’s simple responsive SVG exports too.
Choose **Open SVG from device** in VectorCraft to reopen a downloaded
copy. Use the editor directly for curves, text and complex artwork.

In software-rendered Chromium, the native editor and a scripted
browser request both produced the expected 160 × 100 SVG. The saved
copy matched the manual export byte for byte. A second drawing checked
28,672 positions including blank margins. Switching workspaces kept
the active window in focus. An occupied filename was refused. The
tests used temporary storage and simulated model turns. Live ARM64,
hardware rendering, physical phone use and charges need separate checks.

Use the matching Files, qcodex, Desktop and VectorCraft pins with the
viewer entry and signed declaration. The development build exceeds
the viewer size limit. A release must pass the existing package checks.
No service or deployment settings change with this source review.

## CADCraft measured drawings

Try this in a fresh workspace with CADCraft closed.

> Draw an 80 by 50 mm rectangle starting at (10, 10) and add a 10 mm radius circle at (50, 35). Undo and redo the circle, fit the drawing, save as Documents/Panel.dxf, close it and reopen it from Files. Check the measurements and units. Leave any existing file alone.

For manual entry, use **New mm drawing** and **Draw to size**. In the command line, set the second rectangle point relative to the first with `@80,50`. For the corresponding tool, use absolute corners (10, 10) and (90, 60). Select metric explicitly for a new drawing. Native CADCraft defaults to inches.

The signed browser exposes five `mcp__cadcraft__` tools. Inspect the drawing after the user edits it. Undo and redo apply only to uninterrupted agent changes. A confirmed save retires the current link. For a copy use a new DXF filename. After an uncertain result check Files and the drawing before continuing. The browser supports a subset of native commands, documented in the QCodex README.

In isolated Chromium with software rendering, keyboard and 390-pixel touch emulation produced the same 16,935-byte DXF as scripted tool calls on both layouts. Independent inspection verified millimetres, two entities, the closed rectangle and circle after undo and redo. A person then added a second circle. Undo removed the agent's new line and refused to remove the person's circle. Saving a separate copy preserved the original. Replacing the original with identical bytes blocked a stale write.

The signed CADCraft component stayed at `2877c11c`. All 26 files matched their individual digests and lengths. The earlier total understated the sum by 620,608 bytes. A separate clean build with remapped paths produced 34,952,438 bytes of assets and the identical 16,935-byte DXF for this fixture. It remains isolated. The signed browser completed the drawing task, save and fresh checks using the earlier package. Physical phone keyboards and large drawings remain untested.

### VectorCraft packaging follow-up

A separate optimized build of the pinned engine projected to 108,894,675 bytes under the unchanged 134,217,728-byte limit. Manual and scripted horizontal flips, export and reopen matched all 16,000 reference pixels. The proof used an explicit Binaryen 133 optimization step with the module features specified after Trunk failed to infer them. Reproduce this step in the regular build before release.

## OpenCADStudio measured DXF workflow

> In OpenCADStudio, make a new drawing in millimetres. Draw an 80 by 50 rectangle with its lower left corner at (10, 10). Centre a radius 10 circle at (50, 35). Undo and redo the circle, fit the drawing and save a new Documents/Panel.dxf. Close it, reopen it in OpenCADStudio and check the dimensions and object count. Leave any existing file untouched.

The five browser tools are listed in `apps/opencadstudio/web/workspace-tools.json`. The signed relay keeps the OpenCADStudio namespace distinct from CADCraft even for identical function names. QCodex uses a fresh metric drawing. For manual entry set INSUNITS to 4 before drawing. Leave existing geometry alone when changing insertion units. Opening a DXF through Files defaults to CADCraft. Use **Open With → OpenCADStudio** to choose the other editor.

Keep the WebOS host and the app version together. The embedded package needs both browser modules and the adjacent readable `assembly/viewer/craft-chat.mjs`. Keep the source archive and notices with the package. The Desktop component, QCodex client and signed relay must agree on the available commands. There is no need for an external desktop session.

In isolated Chromium, both keyboard and emulated touch opened the saved drawing through Files. Independent DXF parsing verified the millimetre header, closed rectangle and circle. Scripted provider tests exercised the actual editor on an Intel UHD 620 and a temporary account store. Editing by hand invalidated the next action. After inspecting again, QCodex could undo its own new edit and could not undo the user's circle. Confirmed saves updated the visible folder. Replacement with identical bytes invalidated the old link's save. No live model, billing or production storage was involved.

The previous engine can leave letters in the command line after Ctrl+Z, Ctrl+Y or Ctrl+S. Clear the field with Esc or use toolbar controls. The native keyboard change is a separate candidate. The present review covers the browser wrapper, signed tool contract and source pins. Recheck the assembled guest, physical phone input, signed language requests, service compatibility, storage, Ledger and rollback before live activation.

## OpenCADStudio keyboard and save checks

After saving with Ctrl+S, keep typing in the drawing. In the WebOS editor, drawing shortcuts should leave the command line alone. With the old build, Undo, Redo and Save could turn a subsequent `INSUNITS` command into `ZYSINSUNITS`. There was also a separate focus problem. In Chromium, focusing the frame again moved keyboard input from the canvas to the frame body.

The embedded command field leaves the save and history shortcuts to the existing drawing handler. Other text and clipboard input take the usual path. An open picker or save can return focus to the canvas only in the active drawing and current workspace. It must leave an already focused canvas, another app, a dialog and a text draft alone.

A request made with an expired link after closing the drawing cannot open a new window. The browser clears the link and explains that no new drawing was opened. Use a fresh request with the intended file. For an uncertain save, check the file before taking any further action.

### Reproduce the drawing test

1. With a temporary account store, create a metric drawing. Draw a rectangle from (10,10) to (90,60) and a circle of radius 10 centred at (50,35). Undo and redo the circle, save a new DXF and reopen it.
2. In the active drawing, press Ctrl+Z, Ctrl+Y and Ctrl+S. Enter `INSUNITS` without clicking again or clearing the command line. Check the millimetre setting.
3. With the drawing linked, press Ctrl+S and type `CIRCLE`, `#60,30` and `4`, pressing Enter after each line. Save again. Close the window, check the stale request is refused, then make a fresh request to reopen the file. Independently read the DXF and verify one closed polyline and both circles.
4. Repeat a delayed save while typing in another window or a dialog. Keep the new window active. Check the original file, the saved copy and the matching open Files folder separately.

### Build and verification boundary

Use the WebOS Trunk configuration and the matching browser package. The WebOS hook compares the staged icon with the source logo. It accepts the correct icon checksum and fixes only the known empty checksum caused by simultaneous Trunk writes. It stops on changed bytes, unknown checksums and ambiguous links. Standalone Trunk settings are unchanged. Keep the source archive, licenses, editor modules and adjacent `craft-chat.mjs` with the signed viewer.

The original keyboard failure was reproduced in isolated Chromium. With the new browser host on an unpatched engine, Ctrl+S kept the canvas active on an Intel UHD 620. A second circle typed without clicking survived another save and a fresh open. Delayed saves preserved unrelated input. Ctrl+Z and Ctrl+Y still exposed the stray-letter issue on that older engine, which is why this review also pins the Rust change. Verify the assembled editor against the steps above before rollout. This source review does not certify an ARM64 guest, live model, customer storage or charges.

## First launch in OpenCADStudio

If the browser can draw using software rendering, the WebOS editor stays usable on first launch. Check the **Software rendering** status indicator for details. The command history also records the warning. Large drawings can be slower. If the browser cannot render the drawing at all, the warning still opens. This change applies only to the embedded WebOS editor. It leaves the standalone application and saved preferences alone.

On a small screen, recent command history can temporarily cover the bottom edge of a drawing. Let it fade, or move the pointer away from that area. If the navigation cube covers a corner, enter `NAVVCUBE` in the CAD command field to toggle it. Repeat to restore it. The editor does not change this preference automatically.

### Check a fresh profile

1. Use a new profile with software rendering. Reopen the two-shape DXF from Files. Start typing without dismissing a dialog. Check the warning is still available through its status indicator. Repeat with hardware rendering.
2. Check portrait and landscape touch targets. At 390 CSS pixels with a scale of three, verify that the drawing surface spans 1,170 physical pixels. Match Chromium's device scale with the emulated context and compare the actual device-pixel content box with the backing canvas. Changing only the context scale can make test taps miss their targets.
3. Repeat the shortcut and DXF tests above. Recheck both the normal input path and the host tracking the same drawing. Preserve the user's other windows and files.

These checks used disposable browser fixtures. A later signed QCodex session opened, measured and saved a DXF. We reopened it from Files and in a new chat and checked the bytes independently. Physical phone input remains untested. Package the matching Files and registry versions.
