# Qualifying Cardboard Studio

Use a private working directory on Linux with Python 3.12, Node 24, Git, PostgreSQL 16 binaries, Playwright Chromium and the independent VectorCraft CLI. Only the private fixture uses a disposable PostgreSQL cluster. Never pass it a user data directory. Its reports, keys, dumps and synthetic account details stay outside the repository and the web root.

## Assemble the local copy

Start from the exact parent and submodule commits in [the release guide](../../deploy/CARDBOARD.md). Set `OLD` to the code-only prior public release and `BACKEND` to the actual code-only prior gateway including its installed overlays. Keep both source trees separate from `WORK`. The short local run can use a subset of unchanged viewer assets with the original inventory and exact hashes. Include the desktop, account, Files, VectorCraft engine, runtime manifests and all assets used by the chosen tests. Full viewer coverage requires the entire published tree. The report identifies the local file count and whether the tree was complete.

```sh
set -eu
umask 077
python3 -m venv "$WORK/qa"
python3 -m venv "$WORK/server"
QA="$WORK/qa/bin/python"
PY="$WORK/server/bin/python"
"$QA" -m pip install -r tests/cardboard/requirements.txt
"$QA" -m playwright install chromium --only-shell
"$PY" -m pip install -r deploy/backend-requirements.lock
"$PY" -B tests/cardboard/build.py --previous-viewer "$OLD" --previous-backend "$BACKEND" \
  --vector "$VECTOR" --out "$WORK/test"
```

Use a prebuilt adapter only with both `--encoder` and `--encoder-sha`. A second clean build can compare all local fixture hashes with `--compare "$WORK/test/build.json"`. Keep the CLI independent of the encoder.

## Run the browser tests

```sh
set -- --viewer "$WORK/test/public" --backend "$WORK/test/backend" --python "$PY" --cli "$CLI"
"$QA" -Bu tests/cardboard/edition.py "$@" --work "$WORK/desktop"
"$QA" -Bu tests/cardboard/edition.py "$@" --work "$WORK/phone" --phone
"$QA" -Bu tests/cardboard/qualify.py "$@" --work "$WORK/proof" \
  --previous-viewer "$OLD" --previous-backend "$BACKEND"
```

The edition test uses two loopback ports. It checks the four-item menu, signed-in workshop, generated PDF, editable laser sheets, ZIP, save into Files, import into a new draft, recovery from invalid input and an edit on the regular desktop. The desktop run also opens the other three applications. The regular suite accepts repeated `--section` arguments for focused runs. Set `CARDBOARD_SOFTWARE_WEBGL=1` when using a software renderer. The private work folder includes real test artifacts. Check the scope flags in the result before describing coverage.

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

### Graphics recovery

Use a fresh work directory and the same desktop `edition.py` command for
each of these flags. Leave the original WebGL and phone runs in the suite.

| Option | Browser behavior under test |
| --- | --- |
| `--graphics blocked` | Chromium disables WebGL throughout the session. The Cardboard desktop offers both alternate actions when VectorCraft is selected. |
| `--graphics denied` | The two model canvases throw a browser permission error for WebGL 2. |
| `--graphics partial` | Only the expanded viewer is denied WebGL 2. The tiled view still uses WebGL. |
| `--graphics loss` | The WebGL loss extension drops and restores both contexts while a document is open. |
| `--graphics unavailable` | Both context types return null on the model canvases. The project grid and file operations must still work. |

These checks exercise synthetic projects in a disposable stack. Where a
picture is available, they check pixels and pick a physical part on the top
layer. Each run continues through file validation, reopening on the other
desktop and signing out. The browser tests do not measure physical output.
