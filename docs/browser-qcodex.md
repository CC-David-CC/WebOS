# What works in browser QCodex 0.179.0

**20 December 2026, with a 21 December reopening check · [ksu.codes](https://ksu.codes/) · viewer `e0108600`**

You can type in WordCraft while QCodex edits the same document. We verified both edits in a saved DOCX after closing the browser, signing in again and reopening the file. With separate histories, Ctrl+Z removed the human note and left the agent’s change intact. Ctrl+Y restored the note.

The signed browser offered **28 app functions across four namespaces**. The wider source review contains **274 functions across twelve namespaces**. An app can appear on the desktop before its editor tools are enabled for QCodex.

## 21 December follow-up in review

This branch pins the [browser changes](https://github.com/CC-David-CC/webos-qcodex/blob/02bad696bbde0a4a89db56ad9788a5ac0f1ed17453dee269a410ec6cb959a378/docs/browser-qcodex-179.md) for WordCraft’s `Documents/` spelling and the guest startup warning. The browser also exercises the PdfCraft revision callback in its tests. Isolated checks with the ARM64 guest and the WordCraft editor passed. The signed results on this page belong to [the previous edition](https://github.com/CC-David-CC/WebOS/blob/54ec791697d9499b888d4fa1e40925a5340156bf/docs/browser-qcodex.md). These changes still need their signed retest.

## GridCraft in isolated testing on 21 December

The [workbook review](browser-qcodex-179-review.md#gridcraft-workbook-review) adds 23 GridCraft tools to the existing four app namespaces. Browser QCodex 0.179.0 offered **51 app functions** in that isolated profile. The signed site in this report still offered **28**. The test browser saved formulas, reopened the workbook at $55.00, then changed the quantity in a copy and reopened it at $68.75. In a separate test, typing while Files checked the workbook stopped the pending edit and kept the window linked. The agent could read again before editing. Signed language requests and charges for GridCraft still need a live check.

## Try it with a copy

1. Sign in and open **Apps → Programming → qcodex**. Select a model and choose **Open terminal**. Bash is ready first. Run `qcodex` when it finishes loading. Check `/model` before starting paid work.
2. Use a test document in **Files → Documents**. Commands run automatically and can change account files. File contents and local images may enter the chat and reach the model.
3. For a blank document, try the request below. For an existing one, open it in WordCraft and use **Apps → Edit together** in QCodex. Check the displayed filename. **View** returns to that editor.
4. Keep the tab open while the editor loads. If you switch workspaces, return to the linked file. After a save, check Files and reopen the saved copy. A visible draft or a chat message alone cannot confirm what reached storage.

> Create a WordCraft document with the bold title “Shipping update” and two paragraphs saying “12 orders shipped on Monday.” and “3 orders remain.” Save it as /workspace/Documents/Shipping update.docx. If the name is taken, keep my draft open and ask for another name. Reopen the copy and check the text and formatting.

For collaboration, try this in a linked copy.

> Change only “3 orders remain” to “4 orders remain”. I’m adding a note at the end. Preserve my note, all other text and the bold heading. Save this copy once and read it back.

If a change makes the selection stale, have QCodex read the document again and reselect the text. If a save is interrupted, check the file before retrying. Use the full guest path when a tool requires one. A file shown as `Documents/Example.docx` in Files is `/workspace/Documents/Example.docx` inside QCodex.

## Return to work and check charges

- Use `qcodex resume` in Bash to pick a saved conversation. In the chat, `/goal` checks status. Use `/goal resume` only when you want a paused goal to continue. Check the model and reasoning setting on that chat.
- `/goal pause` stops further goal turns. An in-flight request may still finish and cost credits. Esc interrupts the current response. **×** on the editor link bar disconnects that editor. `/exit` exits QCodex.
- Open the **CC** display to check receipts. Replies, chat titles and goal steps can each use credits. Check pending entries again before repeating a request. Actual costs vary by request.

## Runtime and account components

The browser runs an ARM64 Linux guest. Desktop and the editors stay in the browser. The signed service checks the registered tools and handles saved chat state and accounting. A native QCodex build on a physical Linux desktop is a separate execution path.

| Guide | What it owns | Evidence on this release line |
| --- | --- | --- |
| [Browser QCodex](https://github.com/CC-David-CC/webos-qcodex/blob/5cd4b76dadacdf63a1cb199c8b40bea426f22f8d1fbd4c8c8f2ae8412150fccd/docs/browser-qcodex-179.md) | Browser launcher, signed relay, history, model selection and MCP dispatch | Signed ARM64 sessions on R730. Paused goals require explicit resume. |
| [Native QCodex](https://github.com/CC-David-CC/codex/blob/27faccc57ef346b32f8d7c526af4d10a99d31f8f/docs/browser-qcodex-179.md) | Native CLI used to build the browser guest | Native source `3e0f7999`. The browser needs its matching guest and transport. |
| [Terminal ARM64](https://github.com/CC-David-CC/terminal-arm64/blob/6608b4fa568240597f53ba48272cd49acb2d33b4/docs/browser-qcodex-179.md) | Base Linux terminal and image inputs | Bash ran during startup. The QCodex guest has its own disk and settings. |
| [Desktop](https://github.com/CC-David-CC/desktop/blob/4c0513fc2aa65f7a539b4323a76184e9da2ff8f4/docs/browser-qcodex-179.md) | Window discovery, focus, editor linking and workspaces | Five app functions offered. Linking and switching workspaces passed with a real document. |
| [Files](https://github.com/CC-David-CC/files/blob/c173c51e1d0ee371d1e14e4e25d7326a268b3674/docs/browser-qcodex-179.md) | Account storage, path choices and conversion | Two functions offered. Open, upload, download and reload verified. Same-name folder choices and conversion have separate test coverage. |
| [Weather](https://github.com/CC-David-CC/pohoda/blob/9bfed0f1cabb172b922a9c6a0a4d156d658f4b28/docs/browser-qcodex-179.md) | Weather forecasts and place selection | One function offered. Review the place and units before relying on a result. |
| [Weather Maps](https://github.com/CC-David-CC/isobar/blob/fcd284b1dcaaecc1da06c3b6c2ff7ede93750125/docs/browser-qcodex-179.md) | Manual Weather Maps controls | Separate app. No independent map tool in this viewer. |

## Editor and media coverage

**Live** means a signed browser completed the stated task. **Offered** means the declaration was observed. **Isolated** means the listed checks ran outside the live signed model path. **Untested** indicates missing evidence. Review counts include the live names and exclude terminal tools. The [tool inventory](browser-qcodex-tools.md) lists the exact pairs.

| Guide | Review functions | Signed viewer | What was checked |
| --- | ---: | --- | --- |
| [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/faf29c1b4c1f91dc82b063f81518507b9f0e84d9/docs/browser-qcodex-179.md) | 20 | Live | Separate cursors, focused editing, preserved formatting, save, fresh download, reopening and personal Undo and Redo |
| [GridCraft](https://github.com/CC-David-CC/gridcraft/blob/2a519b136ed08477e452ad5d5131e90e3608cef1/docs/browser-qcodex-179.md) | 23 | Isolated | XLSX quantities, tax formulas, exact currency totals of $55.00 and $68.75 after reopen |
| [DeckCraft](https://github.com/CC-David-CC/deckcraft/blob/eee4da36a43671b9b7474cde9037d079dcc43f97/docs/browser-qcodex-179.md) | 27 | Isolated | Two slides, order, notes, cursor and history behavior, PPTX reopen |
| [PdfCraft](https://github.com/CC-David-CC/pdfcraft/blob/3acb8cfc26ff1c131be6ebc01ed6919cf0d9125c/docs/browser-qcodex-179.md) | 150 | Isolated | Phrase location, rotation of page 2 alone, exported copy and unchanged source. One pinned QCodex test fixture needs a revision callback. |
| [SolidCraft](https://github.com/CC-David-CC/solidcraft/blob/2e7e3ce57da8d89f142c91c407a4aa72b07aa1ce/docs/browser-qcodex-179.md) | 8 | Isolated | 80 × 50 mm plate, 8 mm and 10 mm copies and reopening |
| [FFmpeg](https://github.com/CC-David-CC/engine-ffmpeg/blob/4bfa65e45efffb84c7d5649feed394ba3a370ec2/docs/browser-qcodex-179.md) | Included in Files | Offered | WAV to FLAC through `mcp__files__convert_audio`. The conversion checks used isolated storage. |
| [PhotoCraft](https://github.com/CC-David-CC/photocraft/blob/dd1d2983d1b3ed895c21dd9dcecaa2f6d592f03c/docs/browser-qcodex-179.md) | 27 | Isolated | Mirrored PNG, layers and saved projects |
| [VectorCraft](https://github.com/CC-David-CC/vectorcraft/blob/85ce03cdc958608a619914ee14bd4ce01f7dccc5/docs/browser-qcodex-179.md) | 1 | Isolated | Mirrored SVG copy and source preservation |
| [CADCraft](https://github.com/CC-David-CC/cadcraft/blob/da2071336005b174f0fded453bf04c9858d612db/docs/browser-qcodex-179.md) | 5 | Isolated | Measured rectangle and circle in the default DXF editor |
| [OpenCADStudio](https://github.com/CC-David-CC/OpenCADStudio/blob/f5d4a9517cac49e2e130af7576b56cd1fbabb46e/docs/browser-qcodex-179.md) | 5 | Isolated | Separate DXF editor, keyboard operations and save recovery. DWG remains manual. |

See the [media and CAD guide](browser-qcodex-media-cad.md) for exact file formats and build limitations. Phone-width results use touch emulation. Physical phones remain untested in these runs.

## What changed on the live site

On the earlier `e53b1849` viewer, typing during a turn could leave the agent looking at an outdated revision. The new reader discards queued edits tied to that old selection. A fresh read of the same linked document gives the agent a current cursor. It must reselect the text before changing it.

| Signed R730 check | Observed result | Model and title requests | CC |
| --- | --- | ---: | ---: |
| Earlier `/goal` on `e53b1849` | Created and reopened a DOCX. Independent inspection confirmed the title and both paragraphs. | 16 | 8,162 |
| Joint edit on Intel UHD 620 | Human note, agent quantity, separate Undo and Redo, bold heading, exact saved copy and fresh reopen | 9 | 4,893 |
| Independent joint edit on RTX 3070 | A different prompt and test copy passed the same checks. A fresh SwiftShader browser reopened all four paragraphs. | 10 | 9,717 |
| Occupied filename and deliberate retry | Checked Files, asked for a new name and kept the draft open. A second instruction saved the copy. Both originals stayed byte-identical. | 15 | 14,496 |
| Five-minute rehearsal | One overlapping edit, another manual save, two verified downloads and a fresh software reopen with five exact paragraphs | 11 | 13,274 |
| Esc during a read-only response | One cancelled request, a separate title, no editor command, no replay and an unchanged DOCX after reopening | 2 | 1,956 |

The browser totals matched the ledger, with one posting for each of these billed requests. In the cancellation test, the response used 1,844 CC and the title used 112 CC. The cancelled row had an empty served-model field. The signed receipt matched its request and execution, and the assigned worker matched completed R730 requests. Independent downloads and reopening used zero additional model credits.

The occupied-name run detected the file **before** writing. In a separate earlier attempt, a relative path failed validation, the model checked Files and asked for a different name, and both original files remained intact. That 10-request run cost 14,239 CC. The test browser closed before the draft was checked. A direct storage refusal and safe retry passed with a scripted model. A live collision at the moment of writing, interruption during a write and four hours of mixed editing still need separate verification.

## Find the implementation

- [Release notes and repeatable checks](QCODEX-EDITOR-RELEASES.md)
- [Source review by workflow](browser-qcodex-179-review.md)
- [Component pins, guest digest and review history](browser-qcodex-sources.md)
- [MCP naming and dispatch](mcp-tools.md)
- [Checklist for each release](browser-qcodex-release-checklist.md)
