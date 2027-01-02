# Two designs in browser QCodex

This branch pairs SolidCraft 0.79 with browser QCodex. The account uses the existing eight browser tools. Parameter, section, tolerance, joint and motor requests use `execute`. The desktop installer, QCodex guest disk and WebOS launcher stay on their installed versions. The versioned browser editor and the QCodex JavaScript and stylesheet change together.

## Try two designs

Start in a signed-in WebOS session with an empty practice account. Use a fresh QCodex conversation. Send this request.

> Make two separate SolidCraft designs, both titled Harbor. Build a 30 × 20 × 6 mm plate in the first and a 30 × 20 × 10 mm plate in the second. Leave both unsaved until both are built. Switch back to the first, measure it and save it using the suggested name. Do the same with the second. Tell me the two paths and measured volumes.

The first design should measure 3,600 mm³ and the second 6,000 mm³. In an empty account the files are `Harbor.sc` and `Harbor 2.sc`. A pre-existing name is skipped. Open both files in fresh sessions and confirm that each has one closed body, the right height and the title Harbor.

`new_design` creates a separate unsaved editor, even if the title matches another window. Use the ID from `document.list` to return to a draft with `document.activate`. Both are commands of `execute`. Only the current conversation's unchanged, unsaved designs are eligible. A stopped turn, replaced editor, new conversation or manual change can invalidate a link. Resume a saved design by its exact Files path. When a saved file is linked, QCodex can switch back to another unchanged version opened or saved in this conversation. It checks the account revision and any open editor before moving the link. No switch writes a file. See the [editor contract](../apps/solidcraft/webos/README.md).

## Check a saved design and motor warnings

Use the [Prism 0.79 workshop](https://github.com/CC-David-CC/codex/tree/5294a23860bc4336fef10b1724d440442368a5cc/qcodex/examples/library/desktop/solidcraft/prism). Copy the starting file into an empty practice folder for each exercise. Check the original hash after every exercise.

- The fit request produces `Ready.sc` with 0.50 mm clearance and a 0.30–0.70 mm worst-case range. Reopen the file and verify both named volume measurements.
- The turn request reverses the joint, simulates the move while still at zero, then drives it to +45°. Reopen `Apricot.sc` and check the pointer. Confirm the two named measurements still resolve.
- The section request reads the exact radii of Case and Dial. A highly detailed point list can exceed the browser reply limit. For this example use `sample_tolerance` of 1 and the exact arcs. Try a smaller section if necessary. Never repeat an unconfirmed edit.
- Run the power request twice, first with the original and then with `Reference/Apricot.sc` copied to an empty practice folder as `Prism.sc`. The first file starts at 0°, the second at 45°. Use the same 0° to 45° ramp. For each file the two supply modes should show zero and one warning, then one and two warnings respectively. Check the counts and full warning text in the tool reply and the separate display. Verify saved-chat warnings are marked as historical. The motor limits can pass in every trial. Compare the file hash, active angle and reversal flag before and after each comparison. Inspect the full action history. Reject a run containing any edit, drive or save, including changes subsequently undone. Run the explicit turn request separately to verify that intentional edits still work.

The Files paths `Parts/Prism.sc` and `/workspace/Parts/Prism.sc` identify the same file. Check that account scope, revision checks and the single write on save hold for each spelling.

## Assemble the two WebOS editions

Use [the public cache checklist](PUBLIC-APP-CACHE.md) and a clean checkout at the selected parent. Resolve the desktop and SolidCraft Git links and the full SHA-256 lock for `apps/qcodex`. Use Node 24 with the pinned esbuild 0.28.2, Python 3.12 or later, Rust 1.100.1 with the WebAssembly target and wasm-bindgen 0.2.129. Keep private work directories outside both public roots.

- `BASE` is the installed viewer root. `BASE_SHA` is its independently recorded SHA-256 of `viewer-release.json`.
- `DEVICE` is the device root. Its directory name is the SHA-256 of that edition's `assets/desktop/apps.json`.
- `OLD` and `NEXT` are absolute paths to source trees with the installed browser entry and its transitive inputs in their original relative locations, including the app builder's Node dependencies. Reconstruct the old files from the recorded component revisions and check them against `viewer-build.json`. For the next tree use the pinned QCodex sources and SolidCraft WebOS files. The build checks both installed entries before accepting the new one. Use the recorded esbuild 0.28.2 dependency set.
- `SOURCES` contains the pinned checkouts named `qcodex` and `solidcraft`. `STAGE` is an empty private directory with an absolute path.

Run from the WebOS checkout.

```sh
set -eu
export CARGO_TARGET_DIR="$STAGE/target"
(cd scripts && python3 -B -m unittest test_solidcraft_account_overlay test_solidcraft_draft_overlay test_cadcraft_pdf_overlay)
mkdir "$STAGE/tools"
cp scripts/build_cadcraft_pdf.mjs "$STAGE/tools/"
ln -s "$OLD/platform/runtime/active-system/tools/app-builder/node_modules" "$STAGE/tools/node_modules"
node "$STAGE/tools/build_cadcraft_pdf.mjs" "$OLD" "$NEXT" "$STAGE/bridge"
bash scripts/build_craft_refresh.sh solidcraft "$SOURCES/solidcraft" "$STAGE/engines"
python3 -B scripts/package_craft_engine.py solidcraft "$SOURCES/solidcraft" \
  "$STAGE/engines" "$BASE/viewer-release.json" "$BASE" "$STAGE/output"
python3 -B scripts/assemble_craft_refresh.py "$BASE" "$DEVICE" "$STAGE/output" \
  "$BASE_SHA" "$SOURCES" --only solidcraft --solidcraft-account "$STAGE/bridge"
python3 -B deploy/public_app_cache.py "$BASE" --previous "$BASE" \
  --overlay "$STAGE/output/public" --parent "$(git rev-parse HEAD)" \
  > "$STAGE/next-headers.caddy"
```

### Refresh the Prism instructions alone

On an installation that already has the paired editor and the account warning panel, use the same build through the Node command above. Use the installed SolidCraft sources in both trees and replace only the QCodex instructions in the next tree. The only required checkout in `SOURCES` for this step is `qcodex`. Skip the engine build, engine packaging and paired assembly. Run the following commands in their place.

```sh
python3 -B scripts/assemble_craft_refresh.py "$BASE" "$DEVICE" "$STAGE/output" \
  "$BASE_SHA" "$SOURCES" --prism-guide "$STAGE/bridge"
python3 -B deploy/public_app_cache.py "$BASE" --previous "$BASE" \
  --overlay "$STAGE/output/public" --parent "$(git rev-parse HEAD)" \
  > "$STAGE/next-headers.caddy"
```

Only `desktop.mjs` and `solidcraft-prism.mjs` can change among the compiled inputs. Compare both catalogs with their own predecessors. Only QCodex should have a new entry, with a byte-identical stylesheet. Keep all prior versioned paths and add the new QCodex route. Verify that the eight account tools, guest runtime and all engine receipts are unchanged.

### Update motor results in QCodex

After installing the Prism guide, use the same two source trees and compiler as for a guide update. The new browser inputs for this step are `desktop.mjs`, `solidcraft-mcp.mjs` and `tool-warnings.mjs`. The original workshop, engine outputs, account tool catalog and stylesheet stay in place. Use a clean staging directory for the new pair.

```sh
python3 -B scripts/assemble_craft_refresh.py "$BASE" "$DEVICE" "$STAGE/output" \
  "$BASE_SHA" "$SOURCES" --motor-results "$STAGE/bridge"
python3 -B deploy/public_app_cache.py "$BASE" --previous "$BASE" \
  --overlay "$STAGE/output/public" --parent "$(git rev-parse HEAD)" \
  > "$STAGE/next-headers.caddy"
```

Verify each tool result, the panel and the model answer separately. In the workshop, winding heat is 779.326 µJ and the motor returns 18.393 µJ. The supply takes that energy back or rejects it. The model leaves the destination of rejected energy unspecified. In both cases the heat is the same. A correct warning count or a completed tool call alone cannot establish that the answer is accurate. Repeat with an answer omitting the warnings and verify that both checks are displayed. Reopen the saved chat and verify its historical labels. During the fit exercise, check that the saved copy stays open and contains the requested diameter.

The paired compiler also reproduces CADCraft. Its entry and all its transitive inputs must match exactly. Both editions must use the installed QCodex entry. Check the cache marker for each edition against its own catalog.

A device-only bundle update can leave an older marker when caching is disabled. In that case, keep `DEVICE` on the active device edition. Add `--device-marker-catalog "$PREVIOUS_DEVICE/assets/desktop/apps.json"` to the assembly command only after verifying the previous edition named in the last viewer overlay. The builder checks the disabled marker against those exact bytes and records the independent bundle updates in `inheritedDeviceMarker`. Check that list against the intended changes, verify the size and hash of each file in each retained bundle, and confirm that the active device routes still serve them. Preserve any separately routed menu script. Stop on any other mismatch.

The generated CLI registry includes options for desktop. The unversioned `solidcraft/mcp-tools.json` in the installed viewer is the authority for the account. Keep its digest pinned in QCodex and test against those bytes. The packaging check rejects a changed tool set or an entry built with the CLI digest.

The two sparse trees in `output` go over different, immutable predecessors. Materialize the viewer's `copies.json` paths from the verified predecessor. Retain earlier versioned files. Keep the device login changes, the viewer's Public Safety menu, unrelated packages and protected previews. Check both edition markers independently. The generated header list describes the current entries. Retain all older immutable bundle routes when adding the two new routes. A preview build is unsuitable for activation.

## Acceptance checks

1. Verify the previous QCodex JavaScript and CSS byte for byte. Confirm the warning panel ships in the new JavaScript and stylesheet. Only the SolidCraft and QCodex registry entries can change. Check the launcher order and both desktop scripts on each edition.
2. Run the same-title test above. Undo and redo in the first window while the second still exists. Stop a request, close an editor and start a new conversation in separate tests. A stale ID must never edit a different window.
3. Use a copy of a 0.78 project containing named measurements. Edit a known parameter, save, reopen, change it back and save again. Use the 0.79 CLI to verify the names, values and closed bodies, then check the original file hash.
4. Check the update notification with an unsaved design and verify **Later** leaves the window open. Check older bundle paths, protected previews and both viewer roots before accepting the release.
