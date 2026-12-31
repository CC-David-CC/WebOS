# Two designs in browser QCodex

This branch pairs the SolidCraft 0.77 editor with the browser QCodex bridge and WebOS desktop. It keeps the existing eight browser tools. It does not update the QCodex guest disk, launcher or desktop installer.

## Try two designs

Start in a signed-in WebOS session with an empty practice account. Use a fresh QCodex conversation. Send this request.

> Make two separate SolidCraft designs, both titled Harbor. Build a 30 × 20 × 6 mm plate in the first and a 30 × 20 × 10 mm plate in the second. Leave both unsaved until both are built. Switch back to the first, measure it and save it using the suggested name. Do the same with the second. Tell me the two paths and measured volumes.

The first design should measure 3,600 mm³ and the second 6,000 mm³. In an empty account the files are `Harbor.sc` and `Harbor 2.sc`. A pre-existing name is skipped. Open both files in fresh sessions and confirm that each has one closed body, the right height and the title Harbor.

`new_design` creates a separate unsaved editor, even if the title matches another window. Use the ID from `document.list` to return to a draft with `document.activate`. Both are commands of `execute`. Only the current conversation's unchanged, unsaved designs are eligible. A stopped turn, replaced editor, new conversation or manual change can invalidate a link. Resume a saved design by its exact Files path. When a saved file is linked, QCodex can switch back to another unchanged version opened or saved in this conversation. It checks the account revision and any open editor before moving the link. No switch writes a file. See the [editor contract](../apps/solidcraft/webos/README.md).

## Assemble the two WebOS editions

Use [the public cache checklist](PUBLIC-APP-CACHE.md) and a clean checkout at the selected parent. Resolve the desktop and SolidCraft Git links and the full SHA-256 lock for `apps/qcodex`. Use Node 24 with the pinned esbuild 0.28.2, Python 3.12 or later, Rust 1.100.1 with the WebAssembly target and wasm-bindgen 0.2.129. Keep private work directories outside both public roots.

- `BASE` is the installed viewer root. `BASE_SHA` is its independently recorded SHA-256 of `viewer-release.json`.
- `DEVICE` is the device root. Its directory name is the SHA-256 of that edition's `assets/desktop/apps.json`.
- `OLD` and `NEXT` are source trees with the installed browser entry and its transitive inputs in their original relative locations, including the app builder's Node dependencies. Reconstruct the old files from the recorded component revisions and check them against `viewer-build.json`. For the new entry replace only `apps/qcodex/desktop.mjs`, `apps/qcodex/solidcraft-mcp.mjs` and `apps/solidcraft/webos/chat-editor.mjs` with the selected revisions.
- `SOURCES` contains the pinned checkouts named `desktop`, `qcodex` and `solidcraft`. `STAGE` is an empty private directory with an absolute path.

Run from the WebOS checkout.

```sh
set -eu
export CARGO_TARGET_DIR="$STAGE/target"
python3 -B scripts/test_solidcraft_draft_overlay.py
node scripts/build_solidcraft_drafts.mjs "$OLD" "$NEXT" "$STAGE/bridge"
bash scripts/build_craft_refresh.sh solidcraft "$SOURCES/solidcraft" "$STAGE/engines"
python3 -B scripts/package_craft_engine.py solidcraft "$SOURCES/solidcraft" \
  "$STAGE/engines" "$BASE/viewer-release.json" "$BASE" "$STAGE/output"
python3 -B scripts/assemble_craft_refresh.py "$BASE" "$DEVICE" "$STAGE/output" \
  "$BASE_SHA" "$SOURCES" --only solidcraft --solidcraft-drafts "$STAGE/bridge"
python3 -B deploy/public_app_cache.py "$BASE" --previous "$BASE" \
  --overlay "$STAGE/output/public" --parent "$(git rev-parse HEAD)" \
  > "$STAGE/next-headers.caddy"
```

A separate device bundle update may retain the previous disabled-cache marker. If that happened, supply `--device-marker-catalog /path/to/previous/device/assets/desktop/apps.json` to the assembly command. Use the exact catalog recorded by the last viewer overlay. The builder verifies its digest, the disabled marker and the release. It compares the two catalogs and checks each newer browser bundle. The active device registry remains the input for the new edition. Verify the retained bundle files and their routing on the host before activation. The new marker must match the updated device catalog and profile.

The two sparse trees in `output` go over different, immutable predecessors. Materialize the viewer's `copies.json` paths from the verified predecessor. Retain earlier versioned files. Keep the device login changes, the viewer's Public Safety menu, unrelated packages and protected previews. Check both edition markers independently. The generated header list describes the current entries. Retain all older immutable bundle routes when adding the two new routes. A preview build is unsuitable for activation.

## Acceptance checks

1. Verify the previous QCodex JavaScript and CSS byte for byte. The new CSS must match. Only the SolidCraft and QCodex registry entries can change. Check the launcher order and both desktop scripts on each edition.
2. Run the same-title test above. Undo and redo in the first window while the second still exists. Stop a request, close an editor and start a new conversation in separate tests. A stale ID must never edit a different window.
3. Use a copy of a 0.78 project containing named measurements. Edit a known parameter, save, reopen, change it back and save again. In 0.78 verify the names, values, closed bodies and original file hash. The 0.77 reader can preserve newer fields without exposing their editing tools. Keep originals in their authoring version.
4. Check the update notification with an unsaved design and verify **Later** leaves the window open. Check older bundle paths, protected previews and both viewer roots before accepting the release.
