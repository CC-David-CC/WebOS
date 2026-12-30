# Craft editor refresh for ksu.codes

The December 30 update uses the deployed WebOS source at `85f42410f985` and the
storytold main branches sampled at 07:15 UTC. The WebOS parent pins a merge in
each component on `webos/craft-refresh-20261230`. The first-parent history of
each fork keeps the WebOS integration. The merge's other parent identifies the
upstream revision. The CC-David-CC mirror branch is `main` except where noted.

| Group | Component | Upstream | Mirror branch |
| --- | --- | --- | --- |
| Documents | deckcraft | [`3ca720e0d327`](https://github.com/storytold/deckcraft/commit/3ca720e0d327538516214b261213ca0fa32734df) | `main` |
| Documents | gridcraft | [`a1cb89cd1808`](https://github.com/storytold/gridcraft/commit/a1cb89cd1808f25f7c963c64212c686ef2025206) | `main` |
| Documents | pdfcraft | [`58b865115e42`](https://github.com/storytold/pdfcraft/commit/58b865115e42fe941dddc5390461ee21bd1e87f5) | `main` |
| Documents | wordcraft | [`019c9ad63268`](https://github.com/storytold/wordcraft/commit/019c9ad63268cb8df50503d7529dd1d8c5fca870) | `main` |
| Graphics | designcraft | [`a7202d5b8dcb`](https://github.com/storytold/designcraft/commit/a7202d5b8dcbb00ba294524d9f4d8f91fa8cbf8c) | `main` |
| Graphics | figcraft | [`cb77b1198308`](https://github.com/storytold/figcraft/commit/cb77b1198308da290dd83db9853ea0cb1321856a) | `main` |
| Graphics | photocraft | [`435a42a38084`](https://github.com/storytold/photocraft/commit/435a42a380840bf2f8086c3fd2258d2a96d6d99a) | `main` |
| Graphics | vectorcraft | [`10c75ffafe8f`](https://github.com/storytold/vectorcraft/commit/10c75ffafe8f342b1a561c149c8593931620151e) | `upstream-main` |
| Media | anicraft | [`5e07c6a5dd9e`](https://github.com/storytold/anicraft/commit/5e07c6a5dd9e360c762e60dbca1ccca1f30be4a7) | `main` |
| Media | effectcraft | [`79446981c6bf`](https://github.com/storytold/effectcraft/commit/79446981c6bf38da8fb0c72d77704d0ea68b823e) | `upstream-main` |
| Media | filmcraft | [`d38888bbac7c`](https://github.com/storytold/filmcraft/commit/d38888bbac7c28559a08272ecd4b76c45450f92f) | `upstream-main` |
| Media | lightcraft | [`0b0f10f26f4e`](https://github.com/storytold/lightcraft/commit/0b0f10f26f4e0f4cac45b3adf6b20bfe9a95fa6a) | `upstream-main` |
| Media | soundcraft | [`b34e87ade013`](https://github.com/storytold/soundcraft/commit/b34e87ade013e62cf2df7499aa6811f4a2a71d6a) | `main` |
| Models and materials | cadcraft | [`147821e64ba2`](https://github.com/storytold/cadcraft/commit/147821e64ba25bfb264d90c5c9f8120e5a59b62b) | `main` |
| Models and materials | materialcraft | [`02bde1ccd064`](https://github.com/storytold/materialcraft/commit/02bde1ccd064f3dd856048b128cc9a522f0b89f0) | `main` |
| Models and materials | texturecraft | [`d81788b0e8e4`](https://github.com/storytold/texturecraft/commit/d81788b0e8e431c416235079887fe5954e028123) | `main` |
| Shared libraries | craft-libs | [`49d392b5c7b3`](https://github.com/storytold/craft-libs/commit/49d392b5c7b3bc6f6aba8b5181aa175da27d8c48) | `main` |

## WordCraft selection update

The follow-up pins WordCraft from `webos/wordcraft-live-cursor-20261230`.
The shared Rust writer handles paragraph targeting for desktop and browser
MCP. Use `select_text` with a one-based occurrence for repeated text. For an
explicit body position, `caret.set` uses a zero-based block path and a UTF-8
byte offset. `select.range` takes anchor and focus positions. Use
`para.style` or `para.align` after positioning. Read the document again and
reselect after a human edit. Check the saved document as well as the reply.

For this update build only WordCraft and pass `--only wordcraft` to the
assembler. It checks every omitted Craft gitlink against the installed viewer.
If the device catalog hash is unchanged, keep the installed device directory
and marker. Verify the candidate in a signed-in test session before activation.

## Build the editor engines

The engine build keeps the Cargo locks of the individual editors. The shared
library checkout is pinned separately. Each editor resolves its own tested
crate revisions. The WebOS bridge remains in the component repository.

Use clean component checkouts at the parent gitlinks. Set `SOURCES` to a
directory with one subdirectory per component, including `craft-libs`. Use
absolute paths for all inputs and keep output and Cargo caches outside these
checkouts. Install the `wasm32-unknown-unknown` target for Rust 1.99.1 and
1.100.0. SolidCraft additionally uses Rust 1.100.1. The build script selects the toolchain. Set `WASM_BINDGEN` to the CLI
for 0.2.130 for PhotoCraft and MaterialCraft and 0.2.129 for the others.

SolidCraft keeps its fonts, licenses and workers in its own checkout. For each other editor set `CRAFT_FONTS_DIR` to a clean craft-fonts checkout. Use
`webos/craft-fonts.rev` when present, otherwise use the deployed revision in
`FONT_COMMITS` or `DEFAULT_FONTS` in the packager. When the app includes a
`craft-i18n.rev`, set `CRAFT_I18N_DIR` to the corresponding clean craft-i18n
checkout. Unset the latter for other apps. The packaging step checks the
resource revisions and font file hashes. It includes the license notices.

Run these commands from the WebOS root for each editor with `APP` set to its
component name. Python 3.11 or later and Node 24 are used for release checks.
Use a fresh `SITE` and `STAGE` for the set. Process large engines one at a time.

```sh
export CARGO_TARGET_DIR CRAFT_FONTS_DIR WASM_BINDGEN
bash scripts/build_craft_refresh.sh "$APP" "$SOURCES/$APP" "$SITE"
python3 -B scripts/package_craft_engine.py "$APP" "$SOURCES/$APP" "$SITE" \
  "$BASE/viewer-release.json" "$BASE" "$STAGE"
```

The build includes PDFCraft's OCR worker, VectorCraft's plug-in worker and the
native command catalogs for PhotoCraft, WordCraft, GridCraft, DeckCraft and
PDFCraft. The signed gateway and QCodex pin the exact bytes of the unversioned
`mcp-tools.json` files. Keep those files unchanged. Check the generated catalogs
for dropped commands, removed arguments and new required arguments. Record both
digests in the component receipts. Additional commands in versioned components
require a separate relay review before they can be offered to linked accounts.

## Assemble and check the update

`BASE` is the exact installed viewer's public directory. Check its full file
inventory first. `PREVIOUS` is the SHA-256 of its viewer-release.json.
`DEVICE` is the separately served desktop directory, named by the SHA-256 of its
assets/desktop/apps.json. It can have more recent launchers than the base.
Keep that directory independent so the site retains those changes.

```sh
python3 -B tests/test_craft_refresh.py
python3 -B tests/test_public_app_cache.py
python3 -B scripts/assemble_craft_refresh.py "$BASE" "$DEVICE" "$STAGE" "$PREVIOUS" "$SOURCES"
python3 -B deploy/public_app_cache.py "$BASE" --previous "$BASE" \
  --overlay "$STAGE/public" --parent "$(git rev-parse HEAD)" > "$STAGE/headers.after"
```

The assembler checks the parent pins, source trees, Cargo locks, WebOS wrapper
inputs, receipts, catalogs and cache editions. Use `--preview` only for local
development. The staging directory is sparse. Create two new roots from the
previous roots, replace changed files by rename and populate `copies.json`
from the verified base. Never truncate a file shared with a previous release.
Check the resulting file inventory and run
`scripts/verify_viewer_apps.py NEW_PUBLIC --catalog apps/launchers.json`.

PDFCraft, DeckCraft and GridCraft receive new content-addressed engine and
launcher paths. Add the new public bundle paths to the immutable cache list,
retaining the old URLs. The other apps use their existing entry points with
versioned engine files. Recheck both live roots and service configuration
before switching the viewer and gateway together. Retain the previous roots
and configuration for rollback. Check the public cache markers, component
receipts and active editor canvases from the guest desktop after switching.


## SolidCraft account editor

The December 30 SolidCraft update uses [0.77.0](https://github.com/tangency-labs/solidcraft/commit/6b7d4335fdd70a3c24d9f182b9b6dee0fcb9de13).
Use `--only solidcraft` to change the engine and the corresponding launcher in the viewer and device catalogs.
Keep the signed account registry in place. The new native server exposes more arguments and tools.
The browser tests must exercise its eight supported tools through the account frame.
Use a clean project and verify an 80 × 50 mm plate measures 32,000 mm³ at 8 mm thick and 40,000 mm³ at 10 mm.
Save separate files, undo and redo the edit, close the window, then reopen both and check each volume.
Check both the Forms worker and the fillet worker are present in the new version directory.
The embedded QuickJS runtime needs a Unix clock in microseconds. The packager supplies it
in the generated module so the page and both workers can load without a bare `env` import.
Check the first design opens and there are no module resolution errors in Chromium.
The large geometry crates need substantial memory. Use one build at a time on shared machines.
