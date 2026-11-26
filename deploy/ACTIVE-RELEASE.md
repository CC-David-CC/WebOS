# Active ksu.codes release

The November 25, 2026 viewer release fixes WordCraft's browser Copy Image path and includes site-wide zoom shortcut handling. Fresh WordCraft web preferences start with the Mini Toolbar off.

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `f15326569efd81b40d829c85cab632ecbd1dbae1ce919fb3c428e3eb6a9ea043` | `3088471fa3c58df0a570564296969cefe857283d` |
| Backend | `13193818d7f70b10e01934b3e2ca4c2efdbdd2ede46bda671c1171cbfd87abcd` | `32abd64fcdf494a62ab874799b753d580b4933c2` |

The public viewer contains 135 launcher entries. Desktop and compact Chromium on ksu.codes verified Files recovery and retry in Document Editor, SheetJS Spreadsheet, Data Explorer and PDF.js. Anonymous and registered workflows preserved the original file bytes. The paired HTTPS cutover retained the account issuer and backend instance. Safari and physical-device checks are open.

Desktop source `81eee38a6d9686e9baa3b3a1c2718efbae2ef9e3` is on `webos/browser-zoom-shortcuts`. WordCraft source `68b4545416e75d5f6c88d1673e01a56ffab8a2e4` is on `webos/browser-copy-image`. Hosted Chromium checked the main Desktop, a nested same-origin frame and WordCraft. Ctrl+Minus still inserts an optional hyphen in WordCraft. A private signed-in Chromium replay restored the saved Mini Toolbar choice after reload in the same browser. Hosted Chromium pasted the Wikimedia flag using the browser's Copy Image menu and from a PNG-only clipboard. Plain and formatted text, Undo and Redo, and editable DOCX save and reopen passed. The viewer cutover verified 7 changed files over HTTPS and retained the active backend process and issuer.

The viewer and backend have independent source assemblies. The backend build uses the exact retained production Accounts and Runtime sources recorded in its manifest. GitHub carries the backend input assembly on `release/ksu-backend-20261125`. The build checkout on `main` includes the password reset validation change and the public source pins below.

## Public source pins for retained Craft inputs

| App | Packaged source | Public build checkout |
| --- | --- | --- |
| figcraft | `2837cfdc32e3f2ec9746e7c047189c7f09f540f6` | `db8862f37ffaaebe51bcdbd1ea042751a2ec1720` |
| lightcraft | `fab135fc4ffb5db1354e95a094b19b4cdaf1f872` | `b3eea00a67affbcb1141ac835be4da46420bb053` |
| vectorcraft | `c54691a43f7ab304f083121064bcbab8b7b33a7b` | `70b4dab5687d8923434240f32a5f1c797f7dee4a` |

FigCraft is tree-identical at both commits. LightCraft and VectorCraft use the same runtime source, with public-source documentation and branding differences. The packaged binaries and exact source are retained with the release.

Use the pinned source and the verified prepared app inputs for incremental builds. The commands in [README.md](../README.md#build-the-core-viewer-from-a-checkout) build the core viewer. The clean-checkout packaging check uses the published WordCraft component build and retains the notices for both transitive math dependencies. A full cold rebuild of all hosted apps remains open.

The immediate viewer rollback restores `9bcdfbee40dbaf3ecae3d75856d6d1c90272611d318313d4842aad097e1a5bce` through `/var/backups/webos-wordcraft-copy-image-f15326569efd` on box-webhost. Run that directory's `deploy-viewer.py rollback` as root. The preceding zoom and preferences release rolls back through `/var/backups/webos-site-zoom-9bcdfbee40db`.

[Live release manifest](https://ksu.codes/viewer-release.json)
