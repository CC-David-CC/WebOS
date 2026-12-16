# WordCraft web input and temporary documents

The WebOS app hosts the WordCraft engine under `/wordcraft/`. The engine and the host bundle come from the same selected WordCraft commit for this update. The browser handles editing, export and recovery locally. The existing host still mediates file access.

## What changed

* A page tap can arrive through both pointer and touch input. When the same held primary contact arrives again immediately before a matching touch start, WordCraft drops the extra press and keeps the touch event. This keeps the page gesture from consuming spaces in the first line. A physical drag can still use Space.
* The web input queue lets selection release, keyboard formatting, undo and redo settle before later text is applied. A change of document, selection or editing context can invalidate deferred input.
* Guest documents show the reminder to save and download before closing the tab. Details keeps the last confirmed file path visible through a failed Save As. Temporary files remain scoped to the current tab.

## Reproduction and checks

Build the release engine with the pinned Rust dependencies and local build inputs from `apps/wordcraft/webos/build.py`. Assemble the host with the reviewed engine directory passed to `scripts/build_viewer.mjs` through `--wordcraft-site`. Verify the source commit in the engine receipt, every native asset hash, the module and WebAssembly integrity attributes and the host bundle before release.

Run the WordCraft keyboard tests with the same lockfile and a local dependency cache. Then serve the assembled viewer on an isolated loopback HTTP origin with cross-origin isolation enabled. Use Python with Playwright and Chromium installed.

```sh
cd apps/wordcraft
cargo test --locked --offline -p wordcraft-ui-egui --lib keys::tests::
cd ../..
WEBOS_VIEWER_ORIGIN=http://127.0.0.1:8080 python3 tests/wordcraft_first_line_browser.py
```

The browser check uses fresh guest tabs and keeps account requests local. It dispatches an actual touch at 390 pixels and a mouse click at 1366 pixels. Three rapid batches exercise the transition from selection to typing. The assertion reads the first paragraph of the DOCX submitted to the host before any Undo. The text must be `Café costs A B C D`.

Also check normal typing with the frame clock untouched, mixed accents and spaces, input composition, bold followed by plain text in one batch, Undo, Save, reopening and downloading. Verify that replacing a temporary file under an open editor still triggers the existing identity checks. Confirm the guest warning is readable at narrow widths.

## Release boundary

Switch the complete viewer as a single release. Preserve the previous viewer, its hashed assets and the authorized service configuration. If verification fails, restore the previous viewer and its gateway root together, then verify the served engine and the launcher again. Preserve unsaved browser work and all account data. This change requires no storage migration or model call.
