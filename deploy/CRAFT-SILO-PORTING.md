# Porting an existing WebOS project editor to Craft

## Asset Register review

Qualify the active WebOS editor by creating, saving, closing and reopening a project through My files. Exercise a conflicting write and recover the pending edit. New app schemas may evolve independently of the retired prototypes. The .assetregister format stores the project identity, equipment events, dated assignment and return records, and attachment bytes. Saved condition and event names are stable internal values. Translate the displayed terms separately.

Package all runtime assets. Browser builds use WebOS identity and Files. Keep Puter SDKs, account flows, cloud storage, service endpoints and outbound submission out of active app code. The assembler limits script loading and network connections to the WebOS origin.

Use the existing Desktop document host for Open, Save, Save As, revision confirmation, conflict handling and the identity boundary. The editor supplies validated project contents. Its Rust library can be tested on the native target and built as a cdylib for wasm32-unknown-unknown. Keep the wasm-bindgen CLI version equal to the locked Rust dependency. Vite must package the generated Wasm as a local URL alongside its wrapper.

The host assembler checks the app Git pin against the build receipt. Commit the app on its review branch, build from a clean checkout, then pin the same commit in the host review branch before assembling.

## Browser project integration

Keep the app manifest and `webos/index.mjs` in the app repository. Give each project an extension and schema identifier. The Desktop document host owns file selection, accepted revisions, conflict handling and the pending edit state. Use the editor's preparation stage to validate the project and its attachment references before replacing the open project. Use `mountFramedJsonProject` for a native editor that needs a fresh frame for each document and `projectAttachments` for checking and packing its file bytes. The frame receives WebOS identity and uses temporary storage for its working state. Signed-in projects save through Files and Anon projects follow the guest session lifetime. Keep company, desk and similar boundaries in the app file model.

Run `npm ci` against each app's lock and then `npm test -- --maxWorkers=2 --testTimeout=30000`. Use `node scripts/build_browser_project.mjs apps/<app>` from the WebOS checkout for the production bundle and Git receipt. Use the `files-preview` viewer profile to replay the Office launcher and Files in disposable Chromium. Inspect both the development and production entry paths when removing provider code. Check the built assets for SDKs and endpoints, and record attempted requests and CSP violations in Chromium while exercising the app's actual controls. A blocked provider call still fails qualification.

Asset Register runs its equipment lifecycle and project validation in its Rust crate compiled to Wasm. Expenses runs project validation in its Rust crate compiled to Wasm and uses JavaScript for editing. Their `tools/build-craft.mjs` scripts run Cargo with `--locked` and `--target wasm32-unknown-unknown`, then run wasm-bindgen-cli 0.2.129. The other editors in this browser pass run in JavaScript.

## Language inputs

Craft's lookup implementation is in CC-David-CC/craft-libs, crate craft-i18n. The catalog data and its checker are in CC-David-CC/craft-i18n. At catalog commit 866aff71dd63d8369eb100b9c432b5af1400c22a, there are 52 locale directories plus English source text. Shared translations are in locales/<locale>/common.tsv. App additions belong in locales/<locale>/<app>.tsv. The catalog repository's docs/integration.md explains CRAFT_I18N_DIR and its release checks. Record the actual catalog pin and runtime checks for each published app.
