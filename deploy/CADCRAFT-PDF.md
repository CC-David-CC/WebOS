# Ship the CADCraft PDF tools with WebOS

A PDF import spans three components. The QCodex tools select a file in WebOS Files, the CADCraft browser adapter keeps the selected drawing bound to the request, and the engine imports the vector geometry. Release those components together. The browser guest disk, launcher choices and other editor bundles stay in place.

## Reproduce the existing entries

1. Start with the installed viewer, device catalog and both cache markers. Verify the viewer manifest hash and the device catalog hash. The device directory name is its catalog hash.
2. Make a source root for the previous entries using the hashes in `viewer-build.json`. Populate the module paths under `apps`, `assembly/viewer` and `platform`. Preserve the relative workspace link `node_modules/@webos/runtime` to `../../platform/runtime`. A copied package can change module paths in the output.
3. On the release based on the SolidCraft drafts update, the SolidCraft chat editor must already have the design title validator. The installed CADCraft entry uses the versions of `craft-account-app.mjs` and `craft-account-native.mjs` from WebOS commit `c300907abdae2d0a19275fd2ffb3a7054a3d5587`. Compare their hashes with the installed inputs.
4. Copy the source root with links preserved. In the new copy replace `assembly/viewer/cadcraft-live.mjs` from this checkout and the three QCodex files `desktop.mjs`, `cadcraft-mcp.mjs` and `cadcraft-tools.json` from the QCodex revision pinned in `component-sources.json`. Keep all other inputs identical.

## Build and verify

Use esbuild 0.28.2 and Python 3.11 or newer. The examples below assume the working directory is the WebOS repository root. Set the quoted environment variables to the matching local paths and the verified viewer hash. `SOURCES` contains the individual app checkouts under their lowercase names. Build CADCraft and package its engine into `OUTPUT` with the normal Craft refresh scripts first. Use fresh output directories.

```sh
node scripts/build_cadcraft_pdf.mjs "$PREVIOUS" "$PROPOSED" "$PAIR"
python3 -B scripts/test_cadcraft_pdf_overlay.py
node --test tests/cadcraft-live.test.mjs
python3 -B scripts/assemble_craft_refresh.py "$VIEWER" "$DEVICE" "$OUTPUT" "$VIEWER_SHA256" "$SOURCES" \
  --only cadcraft --cadcraft-pdf "$PAIR"
```

The assembler checks both prior entries, the shared style sheet, each changed source and the QCodex checkout. It rejects a mismatched device catalog or an unrelated changed editor. To include the separate TextureCraft repair, package its engine into the same output first and add `--only texturecraft`. Preview output is for local tests only.

Exercise the update with a new editor and a tab that already received the old HTML. In WebOS Files, choose a vector PDF with a known reference dimension and a separate scan. Check the drawing size and labels against the original after saving and reopening. A scan should prompt for tracing. It must leave the active drawing unchanged. Check that a stale request cannot write to another drawing.

Follow [the public cache release procedure](PUBLIC-APP-CACHE.md) for the paired viewer and device change. Keep the previous files available to open tabs and verify both markers after the switch.
