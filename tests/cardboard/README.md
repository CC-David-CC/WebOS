# Qualifying Cardboard Studio

This directory tests the assembled viewer, released desktop, restricted PostgreSQL gateway, and original VectorCraft readers. It accepts local build inputs only. All accounts, keys, teams, commands, owner data and credit events created during a run belong to disposable clusters. Keep raw work directories private. They contain test credentials, database pages and dumps.

## Build from local commits

Use Linux, Python 3.12, Node 24 with npm, Git with SHA-256 support, rustc and Cargo 1.100.1, and PostgreSQL 18 client **and server** binaries on PATH. Run as an ordinary user. Initialize the local sources listed in `build.py` at their exact parent pins. This includes the local Cardboard and desktop commits and the independent-format Turnover source. The commits have to be available locally before cloning an unpublished branch.

`BASE` is the **public code tree** of the matching December 12 WebOS viewer. Its `viewer-release.json` must hash to `c862898a9658f5b5c1ae451f7e454a61f58f82483762475d700d33fa08287f1a`. No running site, home, keys, data volume or gateway state is a build input. The previous backend package is the unmodified parent `01f69992619c79bcdb42d89ebec3107f9e349808` built with its pinned components. Set `OLD_BACKEND` to its unpacked tree. Set `WORK` to a new, short, private path outside the checkout.

From the WebOS root, with the pinned npm and Cargo dependencies cached locally, run

```sh
umask 077
mkdir -p "$WORK"
python3 tests/cardboard/build.py --base "$BASE" --out "$WORK/a" --offline --jobs 2
python3 tests/cardboard/build.py --base "$BASE" --out "$WORK/b" --offline --jobs 2 --compare "$WORK/a/build.json"
```

Add `--link` to both commands for read-only use on the same filesystem. This hard-links the immutable retained viewer assets. Never modify a retained file. Each build clones HEAD and 58 selected repositories using local object storage and detached working trees. It runs npm ci, the viewer recipe (`files-preview` with the explicit Cardboard flag), `scripts/package_viewer_backend.py --pinned-components`, a verified assembly over the complete matching archive, the two WebOS inventory checks, and the app and desktop Node tests. The recipe hashes each retained member, applies the studio additions and verifies the narrow signed-out recovery change against the compatible desktop. Local guests recheck configuration after a restart and have no registered account to renew. The baseline build identity is retained in `viewer-build.json`. The final overlay in both receipts records the selected parent, desktop, app, launcher catalog, VectorCraft encoder and backend digest. `build.json` records all commands and compares the release, registry, backend, native adapter, and transport archives. This is a reproducible integration build with retained unrelated apps. It does not rebuild the independent engines of those apps.

The backend build uses the locked Cardboard encoder with the sibling VectorCraft crates. The packager makes a temporary Cargo manifest inside its target directory and aliases the two verified source trees as `src` and `vectorcraft`. Only the dependency paths are rebased. That keeps local crate identities relative to the package root across clean checkout locations. Compiler path remapping alone did not make the binaries identical. The temporary manifest and aliases are removed on exit. Compare the binary and archives from independent target directories with `--compare`.

## Run the local review or full suite

Keep the backend interpreter separate from the QA tools.

```sh
python3 -m venv "$WORK/backend-env"
python3 -m venv "$WORK/qa-env"
PY="$WORK/backend-env/bin/python"
QA="$WORK/qa-env/bin/python"
"$PY" -m pip install -r "$WORK/a/backend/backend-requirements.lock"
"$QA" -m pip install -r tests/cardboard/requirements.txt
"$QA" -m playwright install chromium --only-shell
export CARGO_TARGET_DIR="$WORK/reader"
(cd "$WORK/a/source/apps/vectorcraft" && CARGO_PROFILE_DEV_DEBUG=0 cargo build --locked --offline -j2 -p vectorcraft-cli)
CLI="$CARGO_TARGET_DIR/debug/vectorcraft-cli"
```

To try the application interactively, run

```sh
"$QA" tests/cardboard/serve_local.py --backend "$WORK/a/backend" --viewer "$WORK/a/site" --python "$PY"
```

Open `http://127.0.0.1:18475/`, register a synthetic student and choose **Apps → CAD → Cardboard Studio**. The reviewer binds the HTTP server to loopback, disables TCP for PostgreSQL, and removes the temporary database on exit. Use Ctrl+C before starting automated qualification on the same port.

```sh
"$QA" -u tests/cardboard/qualify.py \
  --backend "$WORK/a/backend" --viewer "$WORK/a/site" \
  --previous-backend "$OLD_BACKEND" --previous-viewer "$BASE" \
  --python "$PY" --cli "$CLI" --work "$WORK/q"
```

Use a new directory for each run. Optional repeated `--section` arguments run subsets. `results.json` distinguishes these from a full pass and records the last attempted section if execution stops. Keep assertions enabled. The full run checks the complete viewer and backend inventories at the beginning and end. The results include independent path metrology, actual browser and gateway traffic, screenshots, downloaded files, and the continuous recording. The tests bind only 127.0.0.1 and Unix sockets. Use `--port` to change the local gateway port.

## What the tests establish

- Each section creates a private PostgreSQL cluster with fresh restricted service roles. `provision.py` installs Accounts 001–004, a disabled synthetic operator, Accounts 005–008, Ledger, remaining Accounts, Storage, Chat, Records and then Cardboard 001 and 002. It releases Cardboard for the synthetic instance only. The missing-schema test omits both Cardboard migrations and the release. The server runs from the package, with its own Python environment. No project data is copied from any other environment.
- Desktop, laptop, narrow window, touch tablet and touch phone use the normal Register and Sign in forms, real drawing and WebGL, separate Chromium processes after a gateway restart, and a separate student. The browsers disable outside DNS and set the existing guest weather-map dismissal preference to keep unrelated radar requests offline. No auth data is seeded. The normal runs use the GPU. `CARDBOARD_SOFTWARE_WEBGL=1` is available for hosts that need Chromium SwiftShader.
- My projects contains only the account's saved work. The study library opens on request. In all five window sizes a student browses the library, inspects a model without creating a project and discards an edited copy. The separate studies section checks five matching building/site pairs, opens all ten in WebGL, saves and approves copies, verifies all ten kits and reads their sheets with both VectorCraft readers. Renaming and editing one design keeps a single project ID. Opening the starter again gives a fresh copy. Repeated copies use editable numbered titles. A separate test puts the default blank title beyond the first 64 shelf entries and checks its suggestion without loading a project. Three earlier examples remain under a separate collapsed heading.
- Manual saving is intentional. The timed save tests in the standalone repository still cover that application. WebOS tests include two real idle waits past 30 seconds, Ctrl+S, interrupted strokes, dirty settings and Save, Discard or Cancel on exit. A tab reload uses the browser's own protection. Server failures, a lost acknowledgement, multi-window sign-out, stale drafts, rejection for lack of space, expiry and concurrent windows are exercised separately. The live restart check leaves a dirty window open through backend replacement and requires explicit Save after reconnection. The signed-out restart check requires the normal WebOS status poll to detect a new epoch and the configuration request to finish in the same tab.
- Tests compare independent cell coordinates and both digests against PostgreSQL. They cover archive and revision pagination, legacy URLs, same-team denials, release withdrawal, unauthorized commands, browser reuse, late responses, subject retention, recovery and retirement. A full dump is restored under a separate postmaster. The rollback test runs the prior assembly on the retained database and returns to the candidate. It records the previous desktop's known missing version response separately. The generic WebOS volume permissions file is checked for exactly its four existing tables. Any additional local database or public file fails the test.
- `verify_exports.py` rebuilds occupied boundaries independently and compares path intervals with multiplicity, dimensions, margins, scores, quantities, templates, poster joints, holes, calibration, checksums and archive members. A deterministic set of twelve additional patterns varies scale, corner contacts, holes, repeated layers and score marks. The pinned VectorCraft CLI reopens every AI in the checked kits. The unmodified viewer's separate VectorCraft web engine opens the directly downloaded sheets using its file API. Tests compare its complete editable layers and artboards to the CLI. This compatibility test runs outside the Cardboard workflow. The regular VectorCraft account window's Open command is an account-project picker.
- The `labels` section selects a part in the editor, checks the assembly ID, toggles the black layer through approval and bed changes, and compares the signed preview with the downloaded and bundled PDF. Desktop and touch phone both exercise the placement list, pagination, sheet maps, zoom, download and close controls. The tests compare the two editable cut and score layers with and without the third layer, check malformed option rejection, and verify the saved revision and database counts remain unchanged. Every nonempty plan must list every placement once. The verifier independently groups translated shapes by grid occupancy and score positions.
- Only the recorded demonstration has a cursor ring. It follows actual pointer input. The recording runs in one Chromium page through sign-out and the backend restart, then signs in again. A second student opens the study library, inspects Hilltop Cottage and discards an unsaved copy, ending with the same empty shelf. Independent fresh-process restarts are covered by the five student journeys. The recording receipt includes timestamps for optional instructional captions without capturing any field values. The MP4 is transcoded from the entire browser WebM and the decoded frame counts and elapsed times must match. The registration setup, deliberate failure tests, file inspectors and database probes are separate from the demonstration.

The separate Cardboard repository contains the unchanged standalone acceptance tests and the app-specific contract in `WEBOS.md`. These checks do not certify a physical laser, an Illustrator installation, a lab template, a production rollout, or simultaneous audience capacity.
