# Kritzel PNG copies in My files

This assembly starts at WebOS `6192da028c7c81b472ec4546a84e7965351d459c`. Its independent JFLib checkout starts at `214073a4d705bd12f171232d23179f1a715036ba`. Run `git ls-tree HEAD libraries/jflib platform/desktop` for the integrated pins. Graphics → Kritzel runs the existing JFLib WebAssembly worker, raster compositor and browser input host. Files offers Kritzel through Open With. A regular PNG open retains the existing image association.

Kritzel opens account files through the shared Desktop document host. Save as writes a flattened PNG copy to My files. Opening an existing image protects its source path. A copy saved by the current editor can receive subsequent edits through Save. PNG carries the composite pixels. Editable layer stacks belong to Kritzel's native document format and are outside this workflow.

## Clean build on surface16-2

Use Node 24.22.3, npm 11.19.1, Python 3.14 and Rust 1.100.0 with the wasm32-unknown-unknown standard library. The qualified compiler commit is `0ef1bc386059596dada8fb65b50425aab2ea637a`. The toolchain's bundled lld is LLVM commit `0a5579eb649d3634a9c30ac873300cc2944fa070`. The recipe checks both. Run from the WebOS checkout and choose fresh sibling output directories.

```bash
git submodule update --init --depth 1 apps/{calculator,files,help,linux,pdfcraft,pohoda,terminal,text,wordcraft} libraries/{codemirror,jflib} platform/{desktop,runtime,accounts,login,storage}
npm ci --no-audit --no-fund
mkdir ../jf-linker
ln -s "$(rustc --print sysroot)/lib/rustlib/$(rustc -vV | sed -n 's/^host: //p')/bin/rust-lld" ../jf-linker/wasm-ld
ln -s "$(readlink -f ../jf-linker/wasm-ld)" ../jf-linker/ld.lld
export PATH="$(realpath ../jf-linker):$PATH"
wasm-ld -flavor wasm --version
python3 libraries/jflib/webos/package.py ../jf-package --build-dir ../jf-build
node scripts/build_viewer.mjs --profile files-preview --kritzel-site ../jf-package --output ../jf-viewer
(cd libraries/jflib && python3 build_rs.py test Kritzel --target linux -j 2 --test-jobs 1 --out ../../../jf-native)
(cd libraries/jflib && node tools/tests/web_frames.mjs ../../../jf-build --apps=Kritzel)
node --test tests/{office-file-associations,editor-save-names}.test.mjs apps/files/tests/*.test.mjs platform/desktop/tests/{craft-menu,cad-file-launch,account-document-hosts}.test.mjs
```

Packaging fetches the checked-in Cargo lock for wasm32-unknown-unknown, then runs `python3 build_rs.py app Kritzel --target web --web-mode scalar --release -j 2` with an external output directory. The generated workspace builds offline. The package verifies its resolved registry checksums against the source lock and records both lock hashes, the source tree, tool versions and per-file SHA-256 in component-build.json. The scalar worker runs without cross-origin isolation headers. The package carries the JFLib and Kritzel licenses and third-party notices.

The upstream browser checks use Playwright 1.65.1. Export PLAYWRIGHT_MODULE with the absolute path to that package and CHROME_PATH with the Chromium executable. Run the suite for the packaged app.

```bash
(cd libraries/jflib && node tools/tests/web_apps.mjs ../../../jf-build --engine=chromium --only=Kritzel)
```

## Signed-in desktop replay

Start the development server with a Python environment providing the Accounts and Runtime dependencies. Choose a fresh private root. In a second terminal, serve the unmodified standalone entry point from the build.

```bash
PYTHONPATH="$PWD/platform/accounts/src:$PWD/platform/runtime/src:$PWD/platform/storage/src" python -Bu scripts/run_development.py --public-root "$(realpath ../jf-viewer)" --private-root "$(realpath -m ../private-jf)" --port 0
python3 -u -m http.server 0 --bind 127.0.0.1 --directory ../jf-build/web/Kritzel
```

Export ORIGIN and STANDALONE using the corresponding printed loopback origins, CHROMIUM with the Chromium executable path, and OUT with a new evidence directory. Run `node tests/kritzel_browser.mjs`. The script creates its own disposable account and a 144 × 96 PNG with a green field and a yellow corner. It checks the decoded output pixels, hashes the original, opens the copy in a fresh Chromium context, and exercises the standalone host.

## Physical-phone replay

Use the tester's isolated HTTPS staging origin or an Android USB reverse port to the isolated development server. Use a disposable account.

1. Import the synthetic source PNG to My files. Launch Graphics → Kritzel. Tap Open and select the image. Draw a short contrasting stroke across the middle using one finger.
2. Tap Save as, cancel the picker and check the stroke remains. Tap Save as again, choose My files and use a new name such as Marked.png.
3. Close the app. Sign in again in a fresh browser session. In Files, use Open With → Kritzel for Marked.png. Check the stroke and the yellow corner. Open the original separately and confirm that it still has a plain green center.
4. Record the device, viewport and screenshots of the open picker and edited canvas in portrait. Record any clipped controls or missed touch events. Physical-device results belong with the phone tester.

## Surface16-2 results

The clean web build took 301 seconds and produced a 4,285,023-byte Kritzel.wasm with SHA-256 `45b8c3fab470346eeebd819d63dac2728f7dacdda5b635a0bdb3bc4684867a0e`. All 122 package entries, totaling 4,897,066 bytes, matched the assembled browser site. The source and derived Cargo lock SHA-256 digests were `c12dddc5a4015b4b4324706235a2f0ad74c2cbd0b23d743b7775645995345c39` and `5c50c95419791e93748af2e02ada053af402817d2dd21628e132392a7e11d47c`.

The native Kritzel suite passed 17/17, the WebAssembly frame and input-batching checks passed, and the upstream Chromium suite passed its standard, 150% and 200% DPI cases. The focused WebOS launcher and Files suite passed 73/73.

In Chromium 157.0.8103.38, a mouse stroke changed 520 pixels, including 81 sampled center pixels. The reopened copy matched every decoded pixel after a fresh sign-in. Its PNG SHA-256 was `c66fb25eb6beee3cc49349b1f70520771144bdf6ef1275b61f86261550375ca0`. Canceling Save as preserved the edit. The source retained SHA-256 `8d98a4a55a75641cd9e374457305d345e8af691bc2fb47511f7011c943247934`. A real touch event sequence at an emulated 390 × 844 viewport produced the same changed-pixel count. The standalone app accepted a mouse stroke and its document revision advanced from 1 to 14. Physical-phone replay is pending.
