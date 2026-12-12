# Verifying a viewer source reconciliation

A viewer release can retain older browser bundles when the only changes in a selected repository affect its qualification guide or an independently installed backend. Keep the original build input hashes, receipts and overlay history. Record the old and selected commits alongside the reused package hash. Never relabel a rebuilt application as a reused package.

The December 12 baseline has 13 differences. Calculator, Data Explorer, Digital Logic, Document Editor, the retired Linux X11, PDF Viewer, RISC-V Rust, RustIRC, Spreadsheet and Text differ only in documentation. Surveys, Workspace Wiki and Chat also have server changes. All three selected commits appear in the installed backend manifest. The Linux X11 build uses license and package files under docs, so compare the individual tree entries there. The changed documentation subtree is webos-qa.

## Evidence required

Keep the evidence file private. Obtain the following inputs from a trusted checkout, authenticated repository reads and an independent check of the installed release. The script checks consistency and Git tree hashes. It cannot authenticate a fabricated receipt.

- Set `parent` to the full local assembly HEAD and `baseline` to the SHA-256 of the unmodified viewer-release.json.
- In `trees`, key each changed application by its full source path. Store `deployed` and `selected` with their Git commit oid and tree. A tree contains its oid and all entries with name, integer mode and oid. Include the two docs trees under `docs` when this directory differs.
- In `bundles`, record each active application ID and bundleSHA256 after checking the size and SHA-256 of every package file against the installed registry.
- In `backend`, record the active backend manifest digest and its components after verifying the installed files. Confirm the running process uses this package.

Keep the five release metadata files under their original paths in a baseline folder. The following command generates a separate metadata candidate. The unchanged profile, registry and cache record support verification. Only the release and build metadata differ. No deployment takes place.

    python3 scripts/reconcile_viewer_sources.py BASELINE PROOF.json NEW_DIRECTORY
    python3 scripts/verify_viewer_apps.py NEW_DIRECTORY --catalog apps/launchers.json
    python3 -m unittest discover -s tests -p 'test_*viewer*.py'

Any changed browser code requires its own qualified build and a fresh browser workflow test. Never enable a retired launcher to reconcile its source.
