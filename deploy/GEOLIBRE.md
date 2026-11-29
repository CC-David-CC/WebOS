# GeoLibre map projects in My files

This branch starts at WebOS `6192da028c7c81b472ec4546a84e7965351d459c`. The GeoLibre fork starts at `43ead4e21409446377667e714932a36efa57ca0b`. Run `git ls-tree HEAD apps/geolibre platform/desktop` for the tested source pins. The launcher is under CAD. Its account picker, revision-checked writes and close confirmation come from the shared Desktop document host.

GeoLibre 3.11.0 writes a JSON project with schema version 0.2.0 and default suffix `.geolibre`. Files also recognizes `.geolibre.json`. Select **Open With → GeoLibre** for a GeoJSON FeatureCollection, or launch GeoLibre and use **Import** to add the dataset to the current map. The project embeds the features. Saving after opening GeoJSON asks for a project name. Plain JSON and the default GeoJSON opener keep their established routing.

The first workflow uses the native MapLibre canvas and a blank local basemap. It covers local vector layers, styling and camera state. Optional JupyterLite, external tiles, cloud accounts, remote plugins and other online engines are outside its qualification. The standalone browser distribution lives in the component's `apps/geolibre-desktop/dist`. The WebOS package also carries the dependency license inventory, the gdal3.js license and notice, the MapLibre license and GeoLibre's notices.

## Rebuild and replay on desktop

Use Node 24.22.3, npm 11.19.1 and Python 3.14 on surface16-2. The checked-in npm lock selects MapLibre GL JS 6.19.0. A separate Python environment must provide the development server's aiohttp, argon2 and cryptography dependencies. Start at the root of this WebOS checkout. Choose new output directories outside the checkout.

```bash
git submodule update --init --depth 1 apps/{geolibre,calculator,files,help,linux,pdfcraft,pohoda,terminal,text,wordcraft} libraries/codemirror platform/{desktop,runtime,accounts,login,storage}
npm ci --no-audit --no-fund
RAYON_NUM_THREADS=2 UV_THREADPOOL_SIZE=2 NODE_OPTIONS=--max-old-space-size=7100 python3 apps/geolibre/webos/package.py ../geo-package
node scripts/build_viewer.mjs --profile files-preview --geolibre-site ../geo-package --output ../geo-viewer
(cd apps/geolibre && node --import tsx --test --test-concurrency=2 tests/{project,file-names,layer-defaults,embed-bridge,build-project-snapshot}*.test.ts)
node --test tests/{office-file-associations,editor-save-names}.test.mjs apps/files/tests/*.test.mjs platform/desktop/tests/{craft-menu,cad-file-launch,account-document-hosts}.test.mjs
PYTHONPATH="$PWD/platform/accounts/src:$PWD/platform/runtime/src:$PWD/platform/storage/src" python -Bu scripts/run_development.py --public-root "$(realpath ../geo-viewer)" --private-root "$(realpath -m ../private-geo)" --port 0
```

The service creates its private directory on first launch and prints its loopback origin. In another terminal serve the standalone dist with `python3 -m http.server 0 --bind 127.0.0.1 --directory apps/geolibre/apps/geolibre-desktop/dist`. Set ORIGIN and STANDALONE to those two printed origins, CHROMIUM to the Chromium executable, and OUT to a fresh evidence directory. Run `node tests/geolibre_browser.mjs` with those variables exported. The script generates its own synthetic dataset and disposable credentials. It records the two native project files, Chromium version, hashes and screenshots outside Git.

## Physical phone replay

Use the tester's isolated HTTPS staging origin or an Android USB reverse port to the development server. Check that CAD contains GeoLibre. Register a disposable account. Upload a small WGS84 GeoJSON FeatureCollection to My files. The coordinates and properties used on desktop are in the browser test's dataset.

1. Select the dataset in Files, use Open With and choose GeoLibre. Expand Layers. Double-tap the layer name to rename it. Pan or pinch the map and record its view.
2. Tap Save, choose My files and enter `Park.geolibre`. Close the editor. Sign in again in a fresh browser session, open the project directly in Files and compare the shape, name and view.
3. Rename the layer a second time. Use Save as with the name of a different existing project to exercise the conflict. Confirm both the edit and the existing file survive, then Save to the bound path. Reopen and confirm the second name.
4. Check the canvas, Layers control, picker and Save buttons in portrait. Record the viewport, a screenshot, and whether the Apps bar can be restored after minimizing. Device observations belong with the phone tester.

## Surface16-2 results

Chromium Chrome/157.0.8103.38 passed the signed-in round trip and opened the revised map in standalone. The first and second project SHA-256 digests were `2341c6673e7ad592c89064f6b333de6f000acb3dae2ae5764ba21dd632514e78` and `27f8adb6eb2bd0dcbb89336a8987217bd32c75487329d7d22ba55574917e250b`. A conflicting Save As preserved the occupied file and the unsaved rename. The original GeoJSON bytes matched after the second save. The compact run used a 390 × 844 touch viewport. Physical-phone replay is pending.

The component build passed TypeScript and Vite and emitted 1,555 packaged files totaling 218,757,888 bytes. Every file matched the receipt in both the component package and assembled browser site. The 1,073 × 832 canvas capture contained 337,674 polygon-fill pixels and 1,201 outline pixels against the local blank basemap. The selected upstream suite passed 217/217 and the focused Desktop and Files suite passed 73/73.

The isolated viewer also uses three inherited base gitlinks that needed reachable remote refs. The Accounts, Runtime and PdfCraft repositories each expose the original pinned commit on `webos/assembly-6192da0`. The Accounts suite passed 76/76. The combined Runtime and PdfCraft host suite passed 67/67 with Node's `--experimental-vm-modules` flag.
