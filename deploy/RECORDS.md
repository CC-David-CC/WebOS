# Records local review

WebOS pins CC-David-CC/records under apps/records on webos/integration. Its import commit is 8739cc5ed646a085fa251638537e8c9228ce41f0. The upstream tree is src/records in HeyPuter/everything at 4942b165249ac1bec4109063cee242824877309e. The independent app owns its manifest, Vite build, project encoding, import validation and editor. The assembler verifies the app receipt against the selected Git pin and supplies the existing binary-studio document host and style. The host initializes the browser editor with the WebOS public name, session kind and owner. Files owns create, replace, conflict reporting and guest session lifetime.

## Surface16-2 replay

From the WebOS root, use Node 24.22.3 and run the following commands with the pinned Desktop, Runtime, Storage, Accounts, Login, CodeMirror, Files, Text, Terminal, Linux, Help, Pohoda, WordCraft, PdfCraft and Calculator checkouts present.

```bash
npm ci --no-audit --no-fund
(cd apps/records && npm ci --no-audit --no-fund && npm test -- --maxWorkers=1 --testTimeout=30000 && npm run build)
node --test tests/{office-file-associations,editor-save-names}.test.mjs apps/files/tests/*.test.mjs platform/desktop/tests/{craft-menu,cad-file-launch,account-document-hosts}.test.mjs
node scripts/build_viewer.mjs --profile files-preview --records-site apps/records/dist --output ../viewer-review
PYTHONPATH="$PWD/platform/accounts/src:$PWD/platform/runtime/src:$PWD/platform/storage/src" python -Bu scripts/run_development.py --public-root "$(realpath ../viewer-review)" --private-root "$(realpath -m ../private-review)" --port 0
```

The packaged entry uses the mount(host) API. Records opens .records from Management → Records & Reporting and from My files. CSV remains a Text Editor default and can be imported into Records. Signed-in Chromium saved and reopened a base with two linked tables, an edited base name and a text attachment. Save as to an occupied path preserved both saved files and the pending edit. A subsequent Save changed the bytes and reopened the revised name. The 390 × 844 guest run saved a separate project, closed it and reopened it in the same tab. The project disappeared in a fresh guest session. The account file stayed outside guest Files.

## Physical phone replay

1. On the test origin, sign into a disposable workspace. Upload a small CSV in My files. Minimize Files. Select Management → Records & Reporting → Records and use Import. Choose the CSV and confirm the preview.
2. Open an imported row. Add a “Link to another record” field targeting Table 1. Use its picker to create a linked row. Add an Attachment field and pick a small text file from the device. Rename the base and use Save as. Type a name without a suffix and verify the .records name in My files.
3. Close Records, sign in from a fresh browser session and tap the file in My files. Check the row, linked record and attachment. Rename the base. Try Save as to an occupied path. Check the warning, use Save and verify the edit and attachment after another reopen.
4. Start a guest tab. Create and reopen a separately named base there. Check that the signed-in file is absent. Close the tab and check that a fresh guest has no guest project. Record portrait picker reachability with the keyboard open, the test browser version and a screenshot.

Hosted Puter identity, storage and account services are excluded. Data Explorer and Spreadsheet are overlap candidates for tabular imports and exports. Records owns editable relational bases. Phone hardware is assigned to the separate tester.
