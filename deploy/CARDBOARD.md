# Cardboard Studio

[Open the Cardboard desktop](https://cardboard.ksu.codes/) or sign in to [the full desktop](https://ksu.codes/) and choose **Apps → CAD → Cardboard Studio**. Both use the same WebOS username, password and private **My projects** library. If the browser asks again, sign in with the same WebOS credentials.

## Make a print pack

1. Start a new project, copy a study or import a Cardboard `project.json` or kit `.zip` from your device or Files. WebOS validates the selected file, up to 32 MiB. Imported designs open as unsaved copies.
2. Draw the layers and check the shape in 3D. **Save** accepts a revision. Use **Approve this revision** in **Fabricate** to keep that version available while editing a later draft.
3. Select the saved revision and open **Preview PDF & placement list**. Download the plans, the current Illustrator sheet, or **Complete kit .zip**. For an online copy, choose the format and **Save to Files**, then pick a folder and a new name.
4. Print the PDF at actual size. Check the calibration square before cutting. A drawing alone cannot establish the structural stability of a project.

The right-hand menu on the small desktop contains Cardboard Studio, Files, VectorCraft and Account Management. On a narrow phone screen, minimize or close the workshop to reveal the menu. The project catalog and explicit exports in Files are separate. A copy starts its own revision history without inheriting approvals.

## Release inputs

| Component | Source or selection |
| --- | --- |
| Workshop, shell and PostgreSQL migrations | [cardboard.ksu.codes](https://github.com/CC-David-CC/cardboard.ksu.codes/tree/webos/cardboard-dual-site), pinned under `apps/cardboard-studio` |
| Existing desktop, launcher and layout | [desktop](https://github.com/CC-David-CC/desktop/tree/webos/cardboard-20261228), pinned under `platform/desktop` |
| WebOS parent | This checkout, including `scripts/assemble_cardboard_viewer.py`, `scripts/package_cardboard.py` and `scripts/run_development.py` |
| Base viewer receipt | `f74859d177dbe7881d3b477b84823d2ca9ab57174965f8fb34b4ad48b53b1592` |
| Print library | [VectorCraft 2eebff98](https://github.com/CC-David-CC/vectorcraft/tree/2eebff98d8c8d88de03ae8adc88354db1f8fcb17), selected by `laser/vectorcraft.rev` for the adapter only |

The assembler accepts the matching prior viewer tree. The output is an additive overlay with 185 launcher entries and 185 bundles. The 152 guest launchers and the existing VectorCraft editor remain unchanged. The private gateway package contains the model, geometry, rendering, two migrations, adapter and corresponding license files. Keep the adapter, service dependencies, raw test data and host configuration outside the web root.

## Assemble and check

Use the matching browser release and gateway code as inputs. See [the isolated test instructions](../tests/cardboard/README.md) for the fixture builder. For a release, start at a clean parent commit with both app and desktop submodules checked out. The VectorCraft repository needs the historical print library commit available locally.

```sh
set -eu
umask 077
BASE=f74859d177dbe7881d3b477b84823d2ca9ab57174965f8fb34b4ad48b53b1592
python3 -B scripts/assemble_cardboard_viewer.py "$PREVIOUS" "$BASE" "$WORK/overlay"
python3 -B scripts/package_cardboard.py "$WORK/webos_cardboard_backend" --vector "$VECTOR"
python3 -B deploy/public_app_cache.py "$PREVIOUS" --previous "$PREVIOUS" \
  --parent "$(git rev-parse HEAD)" --overlay "$WORK/overlay" > "$WORK/cache.conf"
```

Use a Linux toolchain targeting the host runtime. An already checked native adapter can instead be supplied to the packager with `--encoder` and `--expected` plus its SHA-256. Confirm the service can import the locked dependencies in `deploy/backend-requirements.lock` and execute the adapter. Run a sample through the installed encoder. Place the package beside the selected gateway runner. Give the viewer a new release tree and install changed files by replacing directory entries so the prior tree stays unchanged.

Apply `001_projects.psql` followed by `002_review.psql` with the normal PostgreSQL migration owner and the restricted Files role supplied as the psql variable `files_role`. Register `cardboard-studio` in `webos_files.released_app`. Check the codec, private cleanup, four row-protected tables and function grants. The Files role should access the project data through the functions. A gateway without these migrations must report unavailable storage. Restart the gateway with this package and the matching public tree.

Only the edition entry, the matching workshop document and `/vectorcraft/index.html` allow `https://cardboard.ksu.codes` alongside self in the frame ancestor list. The edition entry uses same-site resource policy. Keep all other policies scoped as before. Retain previous immutable cache paths and add the new hashed workshop directory. The managed subdomain serves the [stateless shell](https://github.com/CC-David-CC/cardboard.ksu.codes/blob/webos/cardboard-dual-site/deploy/EDITION.md) with its exact frame policy. The browser signs in directly on the WebOS origin. The outer shell has no credential processing or database.

Check both public addresses, the restricted menu, sign-in, create, save, import, download, approve, reopen and cross-site draft edits. Use a dedicated test account. Keep browser profiles, downloaded projects and operator receipts private.

## Updating an installed workshop

When the input viewer already has Cardboard Studio, pass its exact
`viewer-release.json` SHA-256 to `scripts/assemble_cardboard_viewer.py`.
The assembler authenticates the prior bundle, updates the existing registry
slot, and leaves the launch order, profile and old content-addressed files
intact. A desktop change in this mode is limited to `active-system/app.js`.
Verify the merged release, including every retained bundle. Add the new
workshop document and immutable assets to the same host rules as their
predecessors while retaining the old paths for existing tabs.

The workshop falls back to a CPU preview when WebGL 2 is blocked or lost.
The separate VectorCraft editor still needs WebGL 2. Its entry on the small
desktop offers a return to the project or Files if the browser denies
graphics access. Run the [graphics checks](../tests/cardboard/README.md#graphics-recovery)
on a disposable stack, then repeat the flow on the affected browser.
