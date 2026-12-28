# Browser QCodex account notes

In a signed-in WebOS desktop go to Programming, open QCodex, choose **Open terminal** and type `qcodex`. Ask “Remember that Harbor leaves from pier 11 at 17:29.” Start a fresh chat and ask “Check my saved notes. When and where does Harbor leave?” To remove the fact, ask “Forget my Harbor departure note and verify that it is gone.”

Each note holds up to 360 Unicode code points. A longer edit is refused. The eight tools search, read, save and forget notes in the signed-in account. Retrieved notes can reach the selected model. Old chats can contain copies of deleted notes. Do not save secrets. This store is separate from AI Chat page attachments, workspace files and desktop QCodex memory.

## Build and deployment

Use the [pinned component](https://github.com/CC-David-CC/webos-qcodex/tree/70950b552628962ba8acfee77e8d526343ab83e7ce35fd56e78f9487bfe4e170) and its [host requirements](https://github.com/CC-David-CC/webos-qcodex/blob/70950b552628962ba8acfee77e8d526343ab83e7ce35fd56e78f9487bfe4e170/docs/openviking.md). In a fresh build, put the independent SHA-256 repository at `apps/qcodex` using the exact pin in `component-sources.json`. Follow [the edition instructions](PUBLIC-APP-CACHE.md) and [the existing build recipe](GUITARCRAFT.md). Check that the previous inputs reproduce the previous edition before substituting the QCodex source.

For the update from the guest recovery edition use a clean copy of the assembly inputs with only the pinned QCodex source changed. The previous public directory, its release digest and the compiled output all belong to the same release chain.

```sh
node scripts/build_guitarcraft_edition.mjs "$assembly" "$compiled"
python3 scripts/assemble_guitarcraft.py "$previous" "$previous_digest" "$compiled" "$overlay" --memory-only
python3 deploy/public_app_cache.py "$previous" --previous "$previous" --parent "$(git rev-parse HEAD)" --overlay "$overlay" > "$rules"
```

The incremental assembler checks the four changed browser inputs against the locked component, both unrelated app bundles, prior notices, the marker and the registered launchers. Retain the existing disk, editor list, old asset paths and preview protections. Stage the signed backend together with the new account launcher. It needs the QCodex package, both memory modules and the existing editor catalogs. The feature stays off unless the server sets `WEBOS_QCODEX_MEMORY=1`. Supply stable host credentials through the existing service configuration. Give the service user a private, writable, local lock directory shared across workers. The deployment assumes a single host. No ledger or schema changes are required.

Before switching, verify isolated operation with a synthetic account, lost-reply behavior, owner separation, a second login, stale edits and the 360-character boundary. Follow the site lock and idle checks. Verify the mounted backend and HTTP readiness before serving the new viewer. Check the public marker, content hashes, previous bundle and Notebook policy. Use separate fresh browser sessions for the signed acceptance, inspect the saved text directly, check the charge receipts and remove the test note.
