# GuitarCraft on WebOS

**Apps → Audio Tools → GuitarCraft** opens a new score. Click a beat and a fret to enter a note. Use the arrow keys for navigation, Space for playback and **Commands** for the editing palette. **Save** writes a GP project. Use **Save as** for a copy. **Export** supports MusicXML, MIDI, WAV, text tab, SVG, PNG and PDF. At narrow widths scroll across the score or choose **Fit width**.

| Capability | Guest | Signed in |
| --- | --- | --- |
| Edit scores and play locally | Yes | Yes |
| Save and reopen in Files | Current tab | Account |
| Download an export | Yes | Yes |
| Control the score from browser QCodex | Sign in first | Seven MCP functions |

Files keeps the default OxiGuitar association for Guitar Pro files. Select a GP, GP3, GP4, GP5 or GPX project and choose **Open With → GuitarCraft**. MusicXML and MXL open directly in GuitarCraft. Use the editor’s own Open dialog for a generic XML or score JSON file.

## A first QCodex session

Open **Apps → Programming → qcodex**, choose **Open terminal** and run `qcodex`. Mention GuitarCraft by name. Try the following in an empty folder with unused file names.

> In GuitarCraft create a blank nine-bar score titled Practice at 98 BPM. Save Practice.gp, reopen it and export Proof.pdf. Keep the project open.

The provider exposes `new_score`, `open_score`, `score_info`, `list_commands`, `edit`, `transpose` and `convert` in `mcp__guitarcraft`. The last five use the native registry. See [argument examples](https://github.com/CC-David-CC/GuitarCraft/blob/06cb97e49c80744351ec9e8576a99abfe8e1c71f/webos/README.md#example-arguments). The model gets the selected tools through the regular QCodex terminal. There is no separate model or key in the score editor.

Both participants see one score, cursor and undo history. Reinspect after a human edit or navigation. Close any open dialog before an agent edit. Successful GP writes update the title and end the current link. Reopen the exact path to continue through QCodex. A conversion creates a new file and leaves the original link in place. The browser verifies the SHA-256 and Files revision. On a conflict keep the editor open and save a separate copy. If the result is uncertain, check Files before issuing another write.

GuitarCraft can export PDF and SVG on its own. To involve another app, name it explicitly. For example, ask QCodex to export the score to PDF in GuitarCraft and then open that file in PdfCraft.

## Source and build

| Component | Revision | Role |
| --- | --- | --- |
| [GuitarCraft](https://github.com/CC-David-CC/GuitarCraft/tree/06cb97e49c80744351ec9e8576a99abfe8e1c71f) | `06cb97e49c80` | Rust engine, WebAssembly, browser controls and native tools |
| [Desktop](https://github.com/CC-David-CC/desktop/tree/a09deeb145bdefcac8b1b4c641cd587e743915ea) | `a09deeb145bd` | Menu, window lifetimes, companion placement and private editor sessions |
| [Files](https://github.com/CC-David-CC/files/tree/1c3aea79153cc8b989dae2b48cf3209ac3b1727f) | `1c3aea79153c` | Exact path resolution, versioned reads and file choices |
| [WebOS QCodex](https://github.com/CC-David-CC/webos-qcodex/tree/6ad7192176cbbf7e9c8da385a734715aef33b4bf893b57c24105edb3d0a9918a) | `6ad7192176cb` | Browser provider, examples, selection, history and signed relay |

Start from this branch with pinned submodules and the separate SHA-256 `apps/qcodex` checkout from `component-sources.json`. Use the locked WebOS and runtime app-builder dependencies with Node 24, esbuild 0.28.2 and Python 3.12 or later. The [GuitarCraft build](https://github.com/CC-David-CC/GuitarCraft/blob/06cb97e49c80744351ec9e8576a99abfe8e1c71f/webos/README.md#build-and-verify) uses the Rust workspace lock, wasm32-unknown-unknown and wasm-bindgen-cli 0.2.130. The full viewer builder accepts `--guitarcraft-core "$PWD/apps/guitarcraft/webos/generated"` after that build.

For the first additive edition, select the previous public viewer and its independently checked release digest. The Desktop checkout must contain the previous Desktop commit as well. Use fresh output paths.

```sh
apps/guitarcraft/webos/build-core.sh
node apps/guitarcraft/webos/native-catalog.mjs
node --test apps/guitarcraft/webos/tests/*.test.mjs
node --test apps/qcodex/tests/guitarcraft-mcp.integration.mjs
node scripts/build_guitarcraft_edition.mjs "$PWD" "$COMPILED"
python3 -B scripts/assemble_guitarcraft.py "$PREVIOUS" "$PREVIOUS_SHA256" "$COMPILED" "$OVERLAY"
python3 -B scripts/verify_viewer_apps.py "$OVERLAY" --catalog apps/launchers.json
```

To refresh the tool selector over the [first GuitarCraft edition](https://github.com/CC-David-CC/WebOS/tree/f8d12bbe00473937a07bda73b45fe62beb199119), give the assembly command the current viewer and its digest and add `--profile-only`. This mode checks that only the browser catalog selector changed among the compiled inputs, checks the editor and Files against their published bundles, and preserves the old QCodex bundle for open sessions. It emits an identical profile for independent verification.

When upgrading from the [selector edition](https://github.com/CC-David-CC/WebOS/tree/1eb2d855c2aa6ea89e84be2efdbd80e135d27bd6), use `--recovery-only` instead. This mode validates every app bundle and permits only the session recovery function to change in the desktop shell. The API needs to finish startup and serve the expected cache manifest before inspecting its process mounts.

The additive builder keeps the previous profile, preview access, desktop safety menu, terminal disk and prior bundle URLs. The parent records the existing live dependency revisions used by the Files and QCodex bundles. The weather source hash is checked against the retained weather release. This corrects an earlier input record without changing the weather component. The edition records all changed runtime inputs and the new bundle hashes. The edition marker covers the final bootstrap, profile and catalog bytes.

Follow [the edition checklist](PUBLIC-APP-CACHE.md). Stage the overlay over a complete copy of the selected viewer, replacing changed files atomically. Keep `NOTICE.txt` beside the score engine. Use the matching signed QCodex service with its complete namespace check. Verify the active service and public roots, the previous release, the unchanged protected paths and idle status under the shared locks before switching. Only this permission group is added. Do not change the model, billing rates or terminal image.

## Acceptance

Run `python3 tests/guest_guitarcraft.py --origin "$ORIGIN" --chromium "$WEBOS_CHROMIUM"` with Playwright and sandboxed Chromium. The script uses fresh guest contexts, a single isolated fret and temporary Files. It checks the launcher, undo and redo, saved title, reopen and play and stop controls at three viewport sizes, plus the desktop Open With choice. It makes no model requests.

For signed-in acceptance use a disposable account. Check that a fresh terminal offers all seven functions, a confirmed GP save can be reopened, the selected title and bar count survive a new editor, an export is readable, and a stale writer cannot replace an intervening human revision. Confirm the Apps and Files controls and the saved chat. A scripted Responses test verifies wiring. A separate real-model trial is needed to evaluate what the model chooses to do.

To test recovery, use an isolated desktop with a disposable guest score. Save an isolated fret, change it without saving, and simulate a new service epoch in the local status fixture. Verify that the policy check still runs. Once the desktop is unblocked, undo and redo the change, save the score and reopen it. The initial guest client has no signed session to renew. Registered accounts must still renew normally. Older open tabs need to load the fixed shell before a restart. Preserve temporary files before reloading a tab.

### Live acceptance on 27 December 2026

The first edition passed in fresh guest Chromium sessions at widths of 1366, 820 and 390 pixels. Two separate signed browser QCodex sessions exercised all seven functions with a real model and explicit instructions.

- One session created a blank score, set its title and tempo, added a bar, saved it, reopened it and read it back. A fresh browser downloaded the same bytes. The score had nine bars and a tempo of 98 BPM.
- The other session opened an eight-bar project with a single test fret, listed the commands, exported a one-page PDF and transposed a copy up one semitone. The original remained byte-identical at fret 3. The copy held fret 4. The PDF rendered with the original tablature.

These are observations for those workflows. The first edition also offered the PdfCraft tools on a score export. After the selector update, the repeat offered 32 tools instead of 182. The exported PDF and GP copy were byte-identical across these two runs. The prompts named the same tools, with fresh output names for the repeat. The guest controls test checks the playback state. It does not verify audio output on physical speakers.
