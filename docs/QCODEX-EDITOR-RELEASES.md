# Browser QCodex editor releases

## WordCraft formatting on 21 December 2026

[ksu.codes](https://ksu.codes/) · [viewer `91fb2f8d9600`](browser-qcodex-sources.md) · Chromium with GPU rendering · ARM64 QCodex 0.179.0 · Qwen4 on R730

The [WordCraft update](https://github.com/CC-David-CC/wordcraft/commit/f55f762561cdc9efe24d5d7d2dcd27eff6d5cbf7) makes `para.style` and `format.state` follow the agent’s selection. We checked two independent cursors in a local fixture. In a separate signed goal, QCodex saved a new DOCX and opened the copy. It used `mcp__wordcraft__select_text` followed by `mcp__wordcraft__execute` on two selections.

| Selection | Agent’s result | Saved DOCX |
| --- | --- | --- |
| Team Update | Heading 1, bold | Heading 1, bold |
| 3 orders remain. | Normal, plain | Normal, plain |

The middle paragraph also stayed plain. The download check initially stopped at a row outside the visible part of Files. After scrolling the list, two fresh Chromium sessions opened the document and downloaded identical bytes. They required no model calls. LibreOffice and python-docx independently confirmed the saved text and emphasis.

**Tool use** fell short of the request to use only WordCraft tools. The agent made 17 WordCraft calls. It also ran two read-only shell checks and used `mcp__files__open_document` for the copy. All edits went through WordCraft.

**Time and cost** were 1,029.67 seconds and 57,341 CC for 21 requests including the chat title. The other 20 requests each offered 45 tools. The first of those requests reused zero input tokens. Across all 20, PCC reused 517,718 of 543,826 cumulative input tokens. Prompt processing took 134.40 seconds. Saving model state at request boundaries took 283.18 seconds. These figures include repeated chat history. The model state saves are separate from the single DOCX save.

## Nine editors in browser QCodex

Viewer `ef3230fe1e92` updated named copies at the start of a new browser goal. The nine editor builds stayed unchanged. The [source record](browser-qcodex-sources.md) identifies the tested client. The [tool comparison](browser-qcodex-tools.md#how-the-five-linux-tool-lists-compare) explains the differences from Linux.

## Signed media, graphics and CAD checks on 21 December 2026

[ksu.codes](https://ksu.codes/) · ARM64 QCodex 0.179.0 · Chromium with GPU rendering · Qwen4 on R730

The nine-editor viewer `68b3a3382c01` added CADCraft and OpenCADStudio. Its directory matched all 184 entries on the signed desktop. Eleven of 182 launchable apps supplied tools. Desktop and Catalog supplied two additional services. We verified menu selection and representative operations. We have not exercised every tool with a live model.

| Viewer | Workflow | Signed result and independent check | Requests | CC |
| --- | --- | --- | ---: | ---: |
| `daa756588e8b` | Files and FFmpeg | Converted WAV to FLAC and back. Every decoded stereo frame matched. | 5 | 5,238 |
| `7780806335e7` | PhotoCraft PNG | Mirrored 6,144 pixels. The source stayed byte-identical. | 3 | 9,699 |
| `7780806335e7` | VectorCraft SVG | A four-rectangle drawing matched all 16,000 mirrored cells. The source stayed byte-identical. | 3 | 7,730 |
| `68b3a3382c01` | PhotoCraft project | Created a layer named Cobalt above Background. The saved project preview matched the PNG pixel for pixel. | 8 | 11,225 |
| `68b3a3382c01` | CADCraft DXF | A new metric drawing contained two objects, one after undo and two after redo. Downloaded 16,935 bytes. | 12 | 11,979 |
| `68b3a3382c01` | OpenCADStudio DXF | The same sequence produced a separate 111,261-byte drawing. | 12 | 8,620 |
| `68b3a3382c01` | CADCraft direct reopen | We named both tools. The agent opened the file and reported the correct geometry. | 4 | 4,057 |
| `68b3a3382c01` | OpenCADStudio direct reopen | The agent chose both tools and reported the correct geometry and units. | 4 | 6,704 |

All saved results had fresh-browser checks without a model call. Independent DXF inspection verified millimetres, one closed rectangle 80 × 50 and a circle of radius 10 at (50, 35). Downloads before and after reopening each drawing matched byte for byte. See [editor instructions](browser-qcodex-media-cad.md) and [engine pins](browser-qcodex-sources.md).

### Failures and retries

- A separate PhotoCraft project attempt on `7780806335e7` used 10 requests and 8,118 CC. A WebGPU device request failed. There was no confirmed save. We reproduced the failure and tested the WebGL2 startup retry in isolation. The signed project test then passed on `68b3a3382c01`.
- In the earlier PNG check, the test expected a different close dialog after the copy was saved. We checked the same source and copy from a fresh session. A separate CAD test first tried to reach Files behind the editor. Repeating that read required no model call.
- A natural-language CADCraft reopen used `mcp__files__open_document`. Files rejected the relative path. The agent retried with an absolute workspace path, opened the right drawing and read both measurements correctly. This used 5 requests and 5,895 CC. We recorded it separately from the direct open above.

### Which tests benefit from a warm prompt?

The 25-tool menu was enough for `app_index` to return the complete directory in two pages. Four requests including the title cost 9,862 CC. The complete menu adds every registered editor definition. Earlier, a seven-editor trial on `7780806335e7` compared 281 functions for 47,614 CC. The following trial used 291 on `68b3a3382c01`.

| Full menu on R730 | Prompt tokens | Reused | New | Prompt time | Generation | Checkpoint save | Worker total | Browser turn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| First question, initial request | 77,041 | 0 | 77,041 | 383.64 s | 16.00 s | 33.64 s | 433.3 s | Included below |
| First question, directory result | 79,806 | 77,386 | 2,420 | 13.92 s | 17.71 s | 35.35 s | 67.1 s | 526.3 s |
| Second question in the same chat | 80,259 | 80,182 | 77 | 1.61 s | 8.87 s | 34.64 s | 45.2 s | 56.6 s |
| New chat in a fresh browser | 77,021 | 73,321 | 3,700 | 20.80 s | 5.91 s | 32.54 s | 59.3 s | 81.4 s |

Both full-menu questions in one chat cost 51,732 CC across 4 requests. The separate chat cost 2,595 CC across 2 requests. These totals include generated titles. The timing rows omit titles. The first browser turn spans the first two requests and its title. Browser turns include the user-visible wait. The worker saves state at the end of the request. Cache hits depend on the token prefix, worker and account. They can include earlier conversation text as well as definitions.

QCodex identified both `flip_copy` functions, all eight requested save commands and both `inspect_drawing` functions. The first question also triggered one unwanted `find_tools` lookup. The follow-up and fresh chat answered from the declarations alone. The editor tests used smaller menus where practical. A fresh browser can verify an existing file without sending any prompt.

Two offline checks replayed 245 selection cases each against the signed names, including all 266 editor functions. They used the client’s serializer and local descriptors. The smaller [repository tests](https://github.com/CC-David-CC/webos-qcodex/blob/96e450b1f118459015ba2bdc2794a6f13e2a96a21e80d2a6d7b4785df61de6d6/docs/browser-qcodex-179.md#quick-check-without-inference) use synthetic tools to check follow-ups, switching between nine editors and the arrival of a new tool. The JavaScript suite passed 312 tests and the Python suite passed 135, including two new menu tests.

### New goals on saved files

We opened a fresh signed browser chat for each editor and gave QCodex a plain-language `/goal`. Seven goals inspected earlier files on `68b3a3382c01`. We downloaded those files before and after and checked that the linked document, revision and bytes stayed the same. The two graphics goals created fresh copies on `ef3230fe1e92`. All nine editors stayed at the same builds across those two viewer versions. We reopened both sources and copies separately and checked the actual files. Each goal recorded completion once.

| Editor | Independently checked result | Tools offered | Requests | Turn seconds | CC |
| --- | --- | ---: | ---: | ---: | ---: |
| WordCraft | Read back the heading and both sentences in order. | 45 | 6 | 185.1 | 10,499 |
| GridCraft | Read quantity 5, subtotal $62.50, tax $6.25, total $68.75 and all three formulas. | 48 | 7 | 231.2 | 13,530 |
| DeckCraft | Quoted both slide titles and both sets of notes, including the change to Tuesday. | 52 | 5 | 204.0 | 13,446 |
| PdfCraft | Found the target phrase on page 2 of 3 and identified the 90-degree rotation. | 175 | 6 | 484.4 | 34,143 |
| SolidCraft | Measured 80 by 50 by 10 mm and a volume of 40,000 cubic millimetres. | 33 | 6 | 223.0 | 13,581 |
| CADCraft | Read two objects, an 80 by 50 rectangle and a circle of radius 10 at (50, 35). | 35 | 5 | 207.9 | 13,715 |
| OpenCADStudio | Read the same geometry in an independently created DXF. | 35 | 5 | 135.1 | 6,608 |
| VectorCraft | Saved a mirrored SVG. Four rectangles and all 16,000 positions matched. | 26 | 5 | 135.2 | 6,448 |
| PhotoCraft | Saved a mirrored PNG. All 6,144 pixels matched. | 52 | 10 | 312.5 | 14,655 |

The browser times cover each goal from submission until the reply. They exclude browser startup and the separate downloads. Counts and credits include generated titles. The two DXF goals each offered both drawing editors. Their names distinguish which editor should receive a call.

VectorCraft wrote the copy through `mcp__vectorcraft__flip_copy`. The agent also used its terminal to list the two SVGs and read the first 300 bytes of the copy. We matched those bytes against the download. This run included an extra terminal read, so it did not meet the stricter editor-only check.

PhotoCraft saved the PNG through `mcp__photocraft__flip_copy`. The model then tried three unsupported checks on an unlinked canvas and a PNG file. It used two terminal commands to find and link the window, despite an explicit request for editor tools only. A final `doc_inspect` matched the dimensions. The file check passed and the instruction check failed. Both fresh file checks matched. One sign-out recorded a 403 on a background gateway request. The repeat closed without errors. Neither reopen involved inference.

An earlier PhotoCraft goal ran a terminal inspection before calling the editor. Its first model reply arrived 148.6 seconds after submission, beyond the two-minute file request window. The copy was unconfirmed. Files held only the unchanged original. We stopped the turn after ten requests and 28,294 CC. The separate successful case used new filenames and specified editor tools only. With the same 52 tool definitions on the same worker, prompt processing went from 77.6 seconds with no reused tokens to 22.7 seconds with 12,439 of 17,469 tokens reused. The wording, generated output and tool order also differed.

GridCraft initially rejected an outdated document reference. QCodex listed the windows, found the right sheet and read both the numbers and the formulas. The initial PDF checker omitted the read-only `page_show` function and failed its tool check. A replay of the recorded calls verified the target page, rotation, unchanged revision and identical file downloads. This replay used no additional model credits. An earlier VectorCraft request exposed a problem with the wording “into a new copy named” and the records QCodex writes when the first turn is a goal. The editor rejected the correct filenames. We stopped that attempt after 14 requests and 28,157 CC. No copy appeared and the original stayed at its first revision. Those charges are separate from the table. The browser now matches both names to the current request and recognizes a new native goal. The tests also cover stale or changed goals and ambiguous filenames. PhotoCraft was the randomly selected final example. These short runs leave physical phones and the deferred four-hour shared editing test open.

The two DXF goals ran consecutively on the same worker. The 35 tool declarations matched exactly. CADCraft’s first model prompt reused none of 14,687 tokens and took 64.9 seconds to process. The next chat used OpenCADStudio, reused 9,640 of 14,685 tokens and took 22.7 seconds to process its first prompt. These are prompt timings. The model generated different answers. Each new task still had its own file checks and bill.

### Named copy follow-up

On `d78b3f5937ca` each signed Qwen4 chat used only the editor’s `flip_copy` and `goals__update_goal`. PhotoCraft mirrored a 96 by 64 PNG. VectorCraft mirrored a 160 by 100 SVG made of four rectangles. A fresh browser reopened each pair without another model call. The source files stayed byte-identical and the independent checks matched all 6,144 pixels and 16,000 SVG sample positions.

| Signed goal | Earlier requests | New requests | Earlier reply time | New reply time | Earlier CC | New CC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PhotoCraft | 10 | 4 | 312.53 seconds | 105.30 seconds | 14,655 | 4,929 |
| VectorCraft | 5 | 4 | 135.24 seconds | 143.84 seconds | 6,448 | 9,409 |

Each row compares one saved result per build on R730. Requests include title generation. PhotoCraft reused 12,439 prompt tokens on both first turns. VectorCraft’s earlier first turn reused 8,566 tokens. The later one started cold. The filenames and instructions also varied. These examples show which calls the model made and how much each run cost. They cannot predict a typical speedup.

One free reopen per editor recorded a background HTTP 403 while signing out, after the files passed inspection. Two additional readbacks opened the SVG correctly but timed out waiting for a quiet browser. All sessions signed out with no model work pending. Keep file checks and sign-out checks separate.

## Linux desktop checks with QCodex

On 21 December 2026, QCodex 0.179.0 used Qwen4 on R730 to edit disposable files. Each run started a fresh Linux profile with one editor and a virtual display. The model could use the app’s MCP tools. Shell execution was disabled. Each window was still visible when the QCodex turn ended.

For setup instructions, see [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/ae74dc249cd313dd1699bd5ada171423672e31ba/docs/browser-qcodex-179.md), [GridCraft](https://github.com/CC-David-CC/gridcraft/blob/eebd45f37a5f1157c5f694e6a85e1a879d9c5ae6/docs/browser-qcodex-179.md), [DeckCraft](https://github.com/CC-David-CC/deckcraft/blob/5eda7f847a8936351ecb46c493062439fc268ed0/docs/browser-qcodex-179.md), [PdfCraft](https://github.com/CC-David-CC/pdfcraft/blob/38b95465a85d45eb5315a590a037b7285b456bc3/docs/browser-qcodex-179.md), [SolidCraft](https://github.com/CC-David-CC/solidcraft/blob/e4bb9249a6b49630f7491d412f2cce8ac7c6d2e7/docs/browser-qcodex-179.md). Browser acceptance and source pins are listed separately for each edition.

| Editor | Tools at start | First window | Whole task | Completed calls | Refused calls | Input tokens | Cached tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| WordCraft | 20 | 94.96 s | 316.19 s | 11 | 1 | 198,227 | 177,399 |
| GridCraft | 23 | 92.76 s | 339.74 s | 22 | 0 | 231,481 | 212,883 |
| DeckCraft | 27 | 103.85 s | 342.87 s | 11 | 1 | 259,329 | 238,131 |
| PdfCraft full | 233 | 736.56 s | 1,371.20 s | 14 | 1 | 1,408,713 | 1,279,610 |
| PdfCraft compact | 25 | 100.82 s | 380.12 s | 15 | 2 | 299,092 | 277,392 |
| SolidCraft | 23 | 145.10 s | 448.39 s | 9 | 1 | 391,828 | 362,275 |

First window measures time from submitting the prompt until a visible editor appeared. Whole task includes model generation, tool calls and the final reply. QCodex reports cumulative input and cached input across a turn. Cached input counts repeated prefixes and can include work from earlier calls. These are individual observations. Context reuse, model choices and host load varied.

### What the saved files showed

* **WordCraft** created a bold heading and two plain paragraphs. Both python-docx and LibreOffice confirmed the text and formatting. A relative save path was refused. QCodex retried with the full path under the agent folder. [Cursor and startup fixes](https://github.com/CC-David-CC/wordcraft/commit/f55f762561cdc9efe24d5d7d2dcd27eff6d5cbf7) were present in this Linux run.
* **GridCraft** changed quantity from four to five and kept three formulas. LibreOffice calculated the new total as $68.75, up from $55.00.
* **DeckCraft** added “on Tuesday” to the speaker note on slide two. It recovered from an invalid slide index. Both rendered slides remained pixel identical. Fifteen XML parts changed only in serialization.
* **PdfCraft** found a phrase on page two and rotated only that page. qpdf, pypdf and PDFium confirmed the file, page angles and pixels. The two PDFs differed only in their modification times. pypdf emitted a cross-reference warning on incremental saves. qpdf’s file check passed.
* **SolidCraft** changed the existing extrusion of an 80 × 50 mm plate from 8 to 10 mm. A native rebuild without cached geometry and separate boundary checks confirmed 32,000 and 40,000 cubic millimetres. The model retried an open command after supplying an option for a different format. The [Linux window fix](https://github.com/CC-David-CC/solidcraft/commit/9bb405edca9dc210dfd81ddcc98d76d1aa9d46b4) kept unsaved work available when a second scripted client reconnected.

Each supplied original kept its digest. The Linux checks validate the listed tasks. A registered tool count alone cannot establish that every operation works.

### Comparing PdfCraft menus

The same PDF prompt and application binaries took **22 minutes 51 seconds** with all 233 definitions and **6 minutes 20 seconds** with the app’s `--compact` mode. Compact mode started with 23 core tools plus `tool_search` and `tool_call`. The model discovered `page_rotate` and `doc_save_copy` at runtime. Uncached input fell from 129,103 to 21,700 tokens. Both runs encountered a lookup before a PDF was open. The compact run also retried a relative path. The timings include those attempts and came from separate runs, so they do not isolate a cache effect.

Two more compact runs used the [desktop lookup fix](https://github.com/CC-David-CC/pdfcraft/commit/38b95465a85d45eb5315a590a037b7285b456bc3). An unbound query can list an empty window. A request with a document ID or revision still requires a matching target.

| Compact run | First window | Whole task | Completed calls | Refused calls | Uncached input |
| --- | ---: | ---: | ---: | ---: | ---: |
| Empty-window lookup fix | 27.89 s | 409.24 s | 22 | 1 | 7,321 |
| Same fix and updated `ui_open` description | 96.60 s | 410.13 s | 16 | 2 | 20,955 |

The first run tried to save the visible PDF through a separate headless session. The second tried the headless command dispatcher twice. Both recovered through `tool_call`. The copies from all four runs rendered identically. The latest run reported 333,961 cached input tokens out of 354,916. The description change alone did not show a speed improvement.

For repeatable tests, check the complete menu locally, then exercise a small task-specific menu with inference. Keep the common prefix stable and measure reported cache hits. A new session may start cold.

## Overlapping inspections in browser QCodex

In an isolated two-terminal test, QCodex asked the same editor for two read-only results in one turn. The previous transport refused one lookup. The [updated client](https://github.com/CC-David-CC/webos-qcodex/blob/1e02122944d0be52568eac90230e95078f833d7c6c116ea99db30b36ea5e180b/docs/browser-qcodex-179.md) returned separate receipts for all four inspections across WordCraft and GridCraft. The test passed in one workspace and again in separate workspaces. Closing one terminal left the other able to read its spreadsheet. The requests used the ARM64 guest and a scripted provider.

A terminal can queue up to three read-only calls on the same connection for up to 12 seconds. A concurrent write receives a busy response. Tests covered changing connections, cancellation, expiry, duplicate calls and unconfirmed results. The earlier five-editor runs below used the preceding client. The signed graphics and CAD editions above include the new client.

## Earlier signed catalog viewer on 21 December 2026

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

See [catalog and cache checks](https://github.com/CC-David-CC/webos-qcodex/blob/96e450b1f118459015ba2bdc2794a6f13e2a96a21e80d2a6d7b4785df61de6d6/docs/browser-qcodex-179.md), [desktop discovery](https://github.com/CC-David-CC/desktop/blob/8ce4e332a32220481afa0c0bfe0de6b5e0229898/docs/browser-qcodex-179.md), [PDF copy verification](https://github.com/CC-David-CC/pdfcraft/blob/da54cac4480175364befe2aed1c590484a38eb49/docs/browser-qcodex-179.md) and [speaker note verification](https://github.com/CC-David-CC/deckcraft/blob/8f4f0ded2200fd1591b87f9dd2b4523058ea7e13/docs/browser-qcodex-179.md). The [build references](browser-qcodex-sources.md) identify the code used in these tests.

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

These earlier checks used scripted calls. The [later Linux runs](#linux-desktop-checks-with-qcodex) used a real Qwen4 model to choose the tools. See that section for the current setup guides, per-run timings and file checks.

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
