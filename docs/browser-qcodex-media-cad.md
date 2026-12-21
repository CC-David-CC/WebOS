# Browser QCodex 0.179 for media and CAD

**20 December 2026 · Release `e0108600` on ksu.codes.** Signed ARM64 QCodex offered 28 app functions across WordCraft, Desktop, Files and Weather. Audio conversion was offered through Files. The four editor namespaces below appear only in the 274-function review. [Desktop](https://github.com/CC-David-CC/desktop/blob/8de3a881728b2470f38803798b0c800f23a34d0e/active-system/desktop-apps.js) applies the viewer’s `qcodexEditors` list when it offers editor tools. Audio conversion depends separately on Files and the worker.

| Workflow | Browser MCP functions | Where to start | Strongest evidence for this workflow |
| --- | --- | --- | --- |
| Audio | `mcp__files__convert_audio`, one of two Files functions | Select a WAV or FLAC in Files and choose **Convert** | Offered live. Isolated conversion and playback passed on Intel and SwiftShader. |
| PhotoCraft | `mcp__photocraft` · 27 | **Open from device** for an image or open a `.pcraft` project | All 27 ran in isolation on Intel UHD 620, NVIDIA GTX 1060 and SwiftShader at 1320 and 390 px. |
| VectorCraft | `mcp__vectorcraft__flip_copy` · 1 | **Open SVG from device** for a simple drawing | Mirrored geometry, pixels, saved SVG and original checked in isolation on SwiftShader at 1360 and 390 px. |
| CADCraft | `mcp__cadcraft` · 5 | Open a DXF in Files or choose **Draw to size → New mm drawing** | Manual and scripted DXF results matched on SwiftShader at 1360 and 390 px. |
| OpenCADStudio | `mcp__opencadstudio` · 5 | In Files choose **Open With… → OpenCADStudio** for DXF | Measured DXF checked on Intel UHD 620 and software. Packaged keyboard, first launch and 390 px touch checks passed in isolation. |

Narrow screens used touch emulation. Physical phones, signed model completion, fresh account readback and billing still need verification for these workflows. See [editor releases](QCODEX-EDITOR-RELEASES.md) for the signed WordCraft results and [source reviews](browser-qcodex-179-review.md) for the earlier checks.

## Save a recording from Files

> Convert /workspace/Audio/Clip.wav to Clip.flac. Keep the original and report the duration.

Use a short 16-bit mono or stereo PCM WAV or FLAC. Give the full virtual Files path and an unused filename in the same folder. The command allows up to 16 MiB per file and 15 MiB decoded, with metadata removed. In the manual dialog choose **Convert → Save new copy → Open copy**. Compare playback and decoded samples. The isolated stereo round trip preserved all 132,000 samples.

[FFmpeg](https://github.com/CC-David-CC/engine-ffmpeg/blob/f076ef7e2a765721c9e858bf6c737f0d0c5391bb/index.mjs) is an on-demand worker pinned at `f076ef7e`. It has no separate launcher or MCP namespace. [Files](https://github.com/CC-David-CC/files/blob/949fccf1db467be8519aab0851c623207bee9e4d/src/convert-audio.mjs) owns conversion and saving, [Desktop](https://github.com/CC-David-CC/desktop/blob/8de3a881728b2470f38803798b0c800f23a34d0e/active-system/desktop-apps.js) supplies the account and worker, and [QCodex](https://github.com/CC-David-CC/webos-qcodex/blob/de18716d6ec49d66dcc00c91184d7ac40e89d58c1914970efd3f06015f979597/files-mcp.mjs) exposes the Files pair. The [viewer builder](../scripts/build_viewer.mjs) checks the codec lock shared with Motion Studio. General video conversion is outside this command.

## Check graphics exports in the review build

> Flip /workspace/Pictures/Flag.svg horizontally and save as Mirror.svg.

Use one artboard of solid rectangles. For a PNG, use the equivalent PhotoCraft request with two PNG names. Start without a linked editor. [Files](https://github.com/CC-David-CC/files/blob/949fccf1db467be8519aab0851c623207bee9e4d/src/photo-copy.mjs) verifies the source, dimensions and reflected pixels before creating a separate file. [The shared adapter](https://github.com/CC-David-CC/webos-qcodex/blob/de18716d6ec49d66dcc00c91184d7ac40e89d58c1914970efd3f06015f979597/photocraft-mcp.mjs) routes each format to its own app. Reopen the export. Save the editable project separately.

[PhotoCraft’s linked editor](photocraft-account-mcp.md) also supports layers, strokes, jobs and data sets. Inspect after manual edits. The [VectorCraft wrapper](../assembly/viewer/vectorcraft-app.mjs) uses WebGL. Its optimized package fit the limit in rehearsal, with an explicit Binaryen step still to reproduce in the regular build.

## Verify the two DXF editors separately

> Draw an 80 × 50 mm rectangle starting at (10, 10). Center a radius 10 circle at (50, 35). Undo and redo the circle, fit the drawing, save a fresh DXF and check both shapes after reopening.

Use different filenames and specify the editor. CADCraft defaults to inches for a new tool-created drawing unless `metric` is true. In OpenCADStudio set `INSUNITS` to `4` before drawing by hand. Both providers use `new_drawing`, `open`, `inspect_drawing`, `execute` and `save`. Each has a separate link. Inspect again after a manual change. Reopen after a confirmed save and check Files before repeating any uncertain write.

The [CADCraft engine](https://github.com/CC-David-CC/cadcraft/blob/2877c11c0afedf1d2858dad82445ddd0ca6d53a3/apps/cadcraft-web/src/account.rs) remains pinned at `2877c11c`. WebOS owns the [dimension form](../assembly/viewer/cadcraft-dimensions.mjs) and [drawing adapter](../assembly/viewer/cadcraft-live.mjs). Rebuild the engine cleanly and reconcile its size receipt before rollout. [OpenCADStudio](https://github.com/CC-David-CC/OpenCADStudio/blob/54dc67f8a5177a3d9869a79645b4413ace654de4/web/workspace-editor.mjs) owns its drawing adapter and [tool definitions](https://github.com/CC-David-CC/OpenCADStudio/blob/54dc67f8a5177a3d9869a79645b4413ace654de4/web/workspace-tools.json). Keep the shared [editor bridge](../assembly/viewer/craft-chat.mjs), matching [QCodex adapter](https://github.com/CC-David-CC/webos-qcodex/blob/de18716d6ec49d66dcc00c91184d7ac40e89d58c1914970efd3f06015f979597/cadcraft-mcp.mjs), source archive and notices together. DWG remains manual. Very short landscape views can obscure the drawing.
