# PhotoCraft in browser QCodex

The editor registers a single `mcp__photocraft` namespace. One example is `mcp__photocraft__doc_inspect`. The CLI supplies 20 headless and 21 window tools for the reviewed revisions, with 26 distinct native names. WebOS adds `flip_copy` for a separate PNG copy. All 27 appear in the linked account host. A prior host that supports only the copy operation can still declare that smaller group. The linked host refuses a missing or changed catalog.

## Assemble matching inputs

Build the native CLI and the editor from the pinned PhotoCraft checkout. Follow [the PhotoCraft packaging steps](../apps/photocraft/webos/README.md). Set `PHOTOCRAFT_WEB_MCP_CLI` for the web package, and include `mcp-tools.json` in the component receipt with its exact byte count and SHA-256. Keep the build receipt and the editor files together.

Generate the two QCodex declarations once when the native catalog changes. Review their diffs and pin the resulting component. The normal viewer build verifies them without writing to the source tree.

```sh
python3 -IB apps/qcodex/tools/craft_catalog.py photocraft "$PHOTOCRAFT_SITE" \
  apps/qcodex/server/photocraft_catalog.py --photo-browser apps/qcodex/photocraft-catalog.mjs
python3 -IB apps/qcodex/tools/craft_catalog.py photocraft "$PHOTOCRAFT_SITE" \
  apps/qcodex/server/photocraft_catalog.py --photo-browser apps/qcodex/photocraft-catalog.mjs --check
```

Supply `--photocraft-site` and the usual `--terminal account-home --qcodex-inputs` options to the viewer build. Keep the corresponding Desktop and Files pins. Install the matching Python catalog beside the signed relay. Never use a development WASM package as evidence of a release build. Preserve support for prior saved tool calls and matching results when changing the signed service.

## Acceptance exercise

1. Use a synthetic account, a small RGB PNG, a second PNG, a fresh destination, and a disposable layered project. Confirm the catalog digest and all 27 names in the guest declaration and signed relay.
2. Link a single canvas. Inspect, draw a complete brush stroke and request both a visible editor screenshot and a clean rendered preview. Check the actual pixels.
3. Undo at the keyboard. An edit using the old revision must fail. Inspect again, explicitly request redo and verify the pixels. The human and agent share history.
4. Place the original PNG, replace it by layer ID, then undo and redo. Test cancellation on an in-flight placement owned by this link. A second link cannot cancel the first job.
5. Import synthetic data sets, export layers and data sets, and reopen the saved project. Check actual output bytes, refusal of occupied destinations, the unchanged source image and the selection of the intended window. Verify dirty close refusal and ordinary clean close.
6. Run `flip_copy` separately on an unlinked source. The original must be unchanged. Repeat the open and export checks with desktop QCodex in both native modes.

Browser authority is narrower than desktop authority. A command name alone does not establish support for every desktop parameter or file format. Check the packaged schema, tool response, editor state and saved output together.
