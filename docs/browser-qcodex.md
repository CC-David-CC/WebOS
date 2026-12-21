# What works in browser QCodex 0.179.0

Use the [shared app directory](https://github.com/CC-David-CC/webos-qcodex/blob/96e450b1f118459015ba2bdc2794a6f13e2a96a21e80d2a6d7b4785df61de6d6/docs/browser-qcodex-179.md) in browser QCodex. Ask **Which apps can edit this document?** or **Compare all available app tools.** Each terminal sees the tools for its current task and keeps its own editor connection. Two terminals can work in parallel on different apps. Files still belong to the signed-in account.

[See the browser tests and signed results by edition](QCODEX-EDITOR-RELEASES.md).

## Nine editors on ksu.codes

**21 December 2026 · Viewer `91fb2f8d9600`.** Open **Apps → Programming → qcodex**, launch the terminal and type `qcodex`. Try “Which apps have tools for opening DXF files?” Ask for the exact editor to work on a file. Choose a new name for a copy and check it in Files.

The signed directory listed 182 launchable apps and two services. Nine editors plus Files and Weather offered tools. The browser starts with 25 functions, adds the relevant editor groups and can offer all 291 for a comparison. See [tool names](browser-qcodex-tools.md) and [measured cache reuse](QCODEX-EDITOR-RELEASES.md).

### Can it check the formatting after a save?

Yes, for the tested WordCraft document. Ask QCodex to reopen the copy, select the title and the last paragraph in turn, and check each style and bold setting. In the [signed test](QCODEX-EDITOR-RELEASES.md#wordcraft-formatting-on-21-december-2026), the agent read the title as bold Heading 1 and the final paragraph as plain Normal. A fresh browser and independent readers confirmed both. The model used two read-only shell commands and Files alongside WordCraft. Asking it to limit itself to one app does not disable the other tools.

### Does the desktop have the same tools?

The Linux and browser clients share the `mcp__app__function` naming convention. Each environment advertises what it can use. See the [five-app comparison](browser-qcodex-tools.md#how-the-five-linux-tool-lists-compare) before copying a desktop command into a browser chat.

## Earlier five-editor catalog

Viewer `daa756588e8b` on [ksu.codes](https://ksu.codes/) offered **240 app and service functions**, plus **13 terminal functions**, on 21 December 2026. Signed Qwen4 runs created and reopened a DOCX, recalculated an XLSX, edited PPTX speaker notes, rotated one page of a PDF copy and measured two solid models. The browser offered the tools needed for each task. [Read the results and limits](QCODEX-EDITOR-RELEASES.md) before editing a shared file.

Seven of 182 launchable apps offered tools. Files and Weather join the five editors. Two more namespaces provide Desktop and Catalog operations. A launcher icon alone does not give the assistant control of an app. The browser uses the registered `mcp__<app>__<tool>` names. Linux desktop servers expose more commands for PdfCraft and SolidCraft. [Compare the two environments](browser-qcodex-tools.md#how-the-five-linux-tool-lists-compare).

## Earlier signed five-editor viewer

**21 December 2026 · [ksu.codes](https://ksu.codes/) · viewer `44d8252d`**

QCodex works with WordCraft, GridCraft, DeckCraft, PdfCraft and SolidCraft. Open a test file, specify the exact file name and describe your change. The [signed results](QCODEX-EDITOR-RELEASES.md) include independent file checks and reopening in a fresh browser. Review the saved copy before relying on an operation that returned an uncertain result.

This viewer offered **236 app functions across eight namespaces** and **13 terminal functions**. Each function has a name like `mcp__gridcraft__read_range`. The [inventory](browser-qcodex-tools.md) separates the tools offered to the model from the 274 functions in the wider review. Opening an app from the desktop does not establish that the app provides tools.

You can type in WordCraft while QCodex edits the same document. We verified both edits in a saved DOCX after closing the browser and signing in again. With separate histories, Ctrl+Z removed the human edit and kept the agent’s edit. Other editors have their own controls.

### Requests to try

| Open a disposable file or start a new one | Try asking QCodex |
| --- | --- |
| WordCraft | Write a memo with a bold title and two paragraphs. Save a new DOCX. |
| GridCraft | Make a four-item invoice at 12.50 each with 10 percent tax. Change the quantity to five, recalculate and save. |
| DeckCraft | Create two slides with speaker notes. Change only the second note and inspect the presentation before saving. |
| PdfCraft | Find a phrase on page 2. Rotate only that page 90 degrees and save a new PDF copy. |
| SolidCraft | Make an 80 × 50 × 8 mm plate, then save a 10 mm thick copy. Measure both. |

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
| [Browser QCodex](https://github.com/CC-David-CC/webos-qcodex/blob/96e450b1f118459015ba2bdc2794a6f13e2a96a21e80d2a6d7b4785df61de6d6/docs/browser-qcodex-179.md) | Browser launcher, signed relay, history, model selection and MCP dispatch | Signed ARM64 sessions on R730. Paused goals require explicit resume. |
| [Native QCodex](https://github.com/CC-David-CC/codex/blob/27faccc57ef346b32f8d7c526af4d10a99d31f8f/docs/browser-qcodex-179.md) | Native CLI used to build the browser guest | Native source `3e0f7999`. The browser needs its matching guest and transport. |
| [Terminal ARM64](https://github.com/CC-David-CC/terminal-arm64/blob/6608b4fa568240597f53ba48272cd49acb2d33b4/docs/browser-qcodex-179.md) | Base Linux terminal and image inputs | Bash ran during startup. The QCodex guest has its own disk and settings. |
| [Desktop](https://github.com/CC-David-CC/desktop/blob/4c0513fc2aa65f7a539b4323a76184e9da2ff8f4/docs/browser-qcodex-179.md) | Window discovery, focus, editor linking and workspaces | Five app functions offered. Linking and switching workspaces passed with a real document. |
| [Files](https://github.com/CC-David-CC/files/blob/d7e52d407e3b671b99112ab63e547950bdeee6c0/docs/browser-qcodex-179.md) | Account storage, path choices and conversion | Two functions offered. Open, upload, download and reload verified. Same-name folder choices and conversion have separate test coverage. |
| [Weather](https://github.com/CC-David-CC/pohoda/blob/9bfed0f1cabb172b922a9c6a0a4d156d658f4b28/docs/browser-qcodex-179.md) | Weather forecasts and place selection | One function offered. Review the place and units before relying on a result. |
| [Weather Maps](https://github.com/CC-David-CC/isobar/blob/fcd284b1dcaaecc1da06c3b6c2ff7ede93750125/docs/browser-qcodex-179.md) | Manual Weather Maps controls | Separate app. No independent map tool in this viewer. |

## Editor and media coverage

**Live** means a signed browser completed the stated task. **Offered** means the declaration was observed. **Isolated** means the listed checks ran outside the live signed model path. **Untested** indicates missing evidence. Review counts include the live names and exclude terminal tools. The [tool inventory](browser-qcodex-tools.md) lists the exact pairs.

| Guide | Browser functions | Signed test | What was checked across editions |
| --- | ---: | --- | --- |
| [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/ae74dc249cd313dd1699bd5ada171423672e31ba/docs/browser-qcodex-179.md) | 20 | Live | Separate cursors, focused editing, preserved formatting, save, fresh download, reopening and personal Undo and Redo |
| [GridCraft](https://github.com/CC-David-CC/gridcraft/blob/eebd45f37a5f1157c5f694e6a85e1a879d9c5ae6/docs/browser-qcodex-179.md) | 23 | Live | Two saved XLSX versions with totals of $55.00 and $68.75. Verified the later file in a fresh browser. |
| [DeckCraft](https://github.com/CC-David-CC/deckcraft/blob/8f4f0ded2200fd1591b87f9dd2b4523058ea7e13/docs/browser-qcodex-179.md) | 27 | Live | The follow-up save was confirmed. Only the notes for slide 2 changed. The file reopened in a fresh browser. |
| [PdfCraft](https://github.com/CC-David-CC/pdfcraft/blob/38b95465a85d45eb5315a590a037b7285b456bc3/docs/browser-qcodex-179.md) | 150 | Live | Saved and reopened the linked copy. Only page 2 rotated. The original stayed unchanged. |
| [SolidCraft](https://github.com/CC-David-CC/solidcraft/blob/e4bb9249a6b49630f7491d412f2cce8ac7c6d2e7/docs/browser-qcodex-179.md) | 8 | Live | Two closed solids measured 32,000 and 40,000 mm³. A fresh browser reopened both. The 8 mm original was unchanged. |
| [FFmpeg](https://github.com/CC-David-CC/engine-ffmpeg/blob/81932169b9d63db67a3669a6756d46065899f5ba/docs/browser-qcodex-179.md) | Included in Files | Live | The WAV to FLAC to WAV conversion preserved every sample. |
| [PhotoCraft](https://github.com/CC-David-CC/photocraft/blob/4bf8af9814c6b4ae7d1e6dfaacc837f398514086/docs/browser-qcodex-179.md) | 27 | Live | All 6,144 pixels of a mirror copy matched. A separate project retained two layers and matched its PNG. |
| [VectorCraft](https://github.com/CC-David-CC/vectorcraft/blob/d0526a18261be53809ad9d8e7c80b922be564302/docs/browser-qcodex-179.md) | 1 | Live | The original SVG stayed unchanged. Four rectangles were reflected in a new SVG. |
| [CADCraft](https://github.com/CC-David-CC/cadcraft/blob/780dc72f142873c43241f1c473c0bb176eeb3b77/docs/browser-qcodex-179.md) | 5 | Live | Two measured entities, one after undo and two after redo. A fresh open preserved the file. |
| [OpenCADStudio](https://github.com/CC-David-CC/OpenCADStudio/blob/e081fafe20066645c4919052ffa6e100d9cdb83d/docs/browser-qcodex-179.md) | 5 | Live | A separate DXF passed the same checks via Open With and the editor’s own tools. DWG editing remains manual. |

See the [media and CAD guide](browser-qcodex-media-cad.md) for exact file formats and build limitations. Phone-width results use touch emulation. Physical phones remain untested in these runs.

## Earlier WordCraft results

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
