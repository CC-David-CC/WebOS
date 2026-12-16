# Opening and saving office files

In a guest workspace, Files selects a particular version of an item. Document
Editor, Spreadsheet and WordCraft carry the selection through the launch and
check it when the editor finishes opening. A different item at the same path
can contain exactly the same bytes. The guest storage provider checks the item
and generation again along with the content hash when committing a save.

Opening the same selection returns to the open document. Opening a replacement
keeps the old draft in a separate window marked **Previous version**. Give
that draft a new name before saving it. Use **Save As** in Document Editor,
change the name and choose **Save** in Spreadsheet, or press F12 in WordCraft.
Download copies from Files before leaving a temporary workspace.

Document Editor writes Codi reports with the .codidoc extension. It can read a
legacy Codi JSON report stored with the .doc extension and save a new copy.
Use WordCraft for actual Word documents. Spreadsheet saves .codisheet files.
CSV and XLSX are explicit exports. The Save shortcut does not export raw CSV.

## Verification

Run the parent routing tests and Desktop's launch tests with the pinned components.

```sh
node --test tests/office-file-associations.test.mjs
node --test platform/desktop/tests/*.test.mjs
WEBOS_TEMPORARY_FILES="$PWD/platform/storage/active-system/storage/browser/temporary-files.mjs" \
  node --experimental-vm-modules --test apps/wordcraft/webos/tests/*.test.mjs
```

The two editor repositories describe the browser tests that consume built
app directories. For an integrated browser check, keep a dirty editor open,
rename the original in Files and upload identical bytes under its old name.
Opening the replacement should leave the draft intact. Verify both downloads
before and after attempting to save that draft, recover it under a new name,
then reopen all three files. Repeat with different bytes and with a replacement
while the editor module is loading.

The signed-in mirror has a separate local version and synchronization protocol.
The temporary workspace tests do not certify an offline account sync.
