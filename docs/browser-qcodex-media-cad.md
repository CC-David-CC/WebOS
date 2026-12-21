# Browser QCodex 0.179 for media and CAD

**21 December 2026 · Signed ARM64 QCodex 0.179.0.** Start with an unused name for each copy. The [release record](QCODEX-EDITOR-RELEASES.md) lists the viewer, model, cost and test boundaries. Desktop offers the configured editor groups. Audio conversion lives in Files.

| Workflow | Browser MCP functions | Where to start | Signed test and independent check |
| --- | --- | --- | --- |
| [Audio conversion](https://github.com/CC-David-CC/files/blob/d7e52d407e3b671b99112ab63e547950bdeee6c0/docs/browser-qcodex-179.md) | `mcp__files__convert_audio` | Choose **Convert** on a WAV or FLAC | A 2.5 second stereo sample at 48 kHz survived a round trip with all 120,000 frames intact. |
| [PhotoCraft](https://github.com/CC-David-CC/photocraft/blob/4bf8af9814c6b4ae7d1e6dfaacc837f398514086/docs/browser-qcodex-179.md) | `mcp__photocraft`, 27 | Choose **Open from device** or open a `.pcraft` project | A mirrored PNG preserved the source. A second project kept two layers and its composite matched the exported PNG. |
| [VectorCraft](https://github.com/CC-David-CC/vectorcraft/blob/d0526a18261be53809ad9d8e7c80b922be564302/docs/browser-qcodex-179.md) | `mcp__vectorcraft__flip_copy`, one | Choose **Open SVG from device** | A 160 × 100 SVG matched four mirrored rectangles across all 16,000 cells. |
| [CADCraft](https://github.com/CC-David-CC/cadcraft/blob/780dc72f142873c43241f1c473c0bb176eeb3b77/docs/browser-qcodex-179.md) | `mcp__cadcraft`, five | For DXF choose **Open** in Files | On reopen the file still contained one closed 80 × 50 mm rectangle and a circle of radius 10 mm at (50, 35). |
| [OpenCADStudio](https://github.com/CC-David-CC/OpenCADStudio/blob/e081fafe20066645c4919052ffa6e100d9cdb83d/docs/browser-qcodex-179.md) | `mcp__opencadstudio`, five | For DXF choose **Open With… → OpenCADStudio** | An independent DXF passed the same geometry check. OpenCADStudio reported millimetres. |

Narrow-screen checks used touch emulation. The signed examples do not establish physical phone behavior or every operation in the wider app suites.

## Ask for a copy in a fresh goal

Upload a four-rectangle drawing as `Flag.svg` to **Files → Documents**. Choose an unused output name. In a new browser QCodex chat try this request.

> `/goal In VectorCraft mirror /workspace/Documents/Flag.svg horizontally into a new copy named FlagCopy.svg in the same folder. Keep the source unchanged. Use the editor tools only and report the saved name and image dimensions. Leave the result open.`

Choose PhotoCraft and two PNG names for a raster mirror. Check the reported dimensions and open both files in Files. The two commands have different namespaces even though both are called `flip_copy`. The signed checks cover these simple inputs.

## Save a recording from Files

> Convert /workspace/Audio/Clip.wav to Clip.flac. Keep the original and report the duration.

Use a short 16-bit mono or stereo PCM WAV or FLAC. Give the full virtual Files path and an unused filename in the same folder. The command allows up to 16 MiB per file and 15 MiB decoded, with metadata removed. In the manual dialog choose **Convert → Save new copy → Open copy**. Compare playback and decoded samples. The isolated stereo round trip preserved all 132,000 samples.

[FFmpeg](https://github.com/CC-David-CC/engine-ffmpeg/blob/f076ef7e2a765721c9e858bf6c737f0d0c5391bb/index.mjs) is an on-demand worker pinned at `f076ef7e`. It has no separate launcher or MCP namespace. [Files](https://github.com/CC-David-CC/files/blob/949fccf1db467be8519aab0851c623207bee9e4d/src/convert-audio.mjs) owns conversion and saving, [Desktop](https://github.com/CC-David-CC/desktop/blob/8de3a881728b2470f38803798b0c800f23a34d0e/active-system/desktop-apps.js) supplies the account and worker, and [QCodex](https://github.com/CC-David-CC/webos-qcodex/blob/1e02122944d0be52568eac90230e95078f833d7c6c116ea99db30b36ea5e180b/files-mcp.mjs) exposes the Files pair. The [viewer builder](../scripts/build_viewer.mjs) checks the codec lock shared with Motion Studio. General video conversion is outside this command.

## Check graphics exports

> Flip /workspace/Pictures/Flag.svg horizontally and save as Mirror.svg.

Use one artboard of solid rectangles. For a PNG, use the equivalent PhotoCraft request with two PNG names. Start without a linked editor. [Files](https://github.com/CC-David-CC/files/blob/949fccf1db467be8519aab0851c623207bee9e4d/src/photo-copy.mjs) verifies the source, dimensions and reflected pixels before creating a separate file. [The shared adapter](https://github.com/CC-David-CC/webos-qcodex/blob/1e02122944d0be52568eac90230e95078f833d7c6c116ea99db30b36ea5e180b/photocraft-mcp.mjs) routes each format to its own app. Reopen the export. Save the editable project separately.

[PhotoCraft’s linked editor](photocraft-account-mcp.md) also supports layers, strokes, jobs and data sets. Inspect after manual edits. The [VectorCraft wrapper](../assembly/viewer/vectorcraft-app.mjs) uses WebGL. The signed package used an optimized Rust build and a separate Binaryen step. Check the final size after rebuilding.

## Verify the two DXF editors separately

> Draw an 80 × 50 mm rectangle starting at (10, 10). Center a radius 10 circle at (50, 35). Undo and redo the circle, fit the drawing, save a fresh DXF and check both shapes after reopening.

Use different filenames and specify the editor. CADCraft defaults to inches for a new tool-created drawing unless `metric` is true. In OpenCADStudio set `INSUNITS` to `4` before drawing by hand. Both providers use `new_drawing`, `open`, `inspect_drawing`, `execute` and `save`. Each has a separate link. Inspect again after a manual change. Reopen after a confirmed save and check Files before repeating any uncertain write.

The [CADCraft engine](https://github.com/CC-David-CC/cadcraft/blob/2877c11c0afedf1d2858dad82445ddd0ca6d53a3/apps/cadcraft-web/src/account.rs) remains pinned at `2877c11c`. WebOS owns the [dimension form](../assembly/viewer/cadcraft-dimensions.mjs) and [drawing adapter](../assembly/viewer/cadcraft-live.mjs). The signed files passed individual size and digest checks. A separate clean build reconciled the package size and produced the same test DXF. It remains an isolated candidate. [OpenCADStudio](https://github.com/CC-David-CC/OpenCADStudio/blob/54dc67f8a5177a3d9869a79645b4413ace654de4/web/workspace-editor.mjs) owns its drawing adapter and [tool definitions](https://github.com/CC-David-CC/OpenCADStudio/blob/54dc67f8a5177a3d9869a79645b4413ace654de4/web/workspace-tools.json). Keep the shared [editor bridge](../assembly/viewer/craft-chat.mjs), matching [QCodex adapter](https://github.com/CC-David-CC/webos-qcodex/blob/1e02122944d0be52568eac90230e95078f833d7c6c116ea99db30b36ea5e180b/cadcraft-mcp.mjs), source archive and notices together. DWG remains manual. Very short landscape views can obscure the drawing.
