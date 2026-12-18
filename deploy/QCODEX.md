# Publish qcodex with a WebOS edition

Use this checklist for the separate signed-in ARM64 app. For first-time installation see the [private service instructions](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-desktop/server/README.md). An upgrade from the credit release needs the existing account and metering schema, the same managed credential and the existing scoped compute balance reader. No new database grants, pricing changes or worker restarts are needed.

## Check a drawing or spreadsheet

Sign in and open **Programming**, then **qcodex**. Start the terminal and run `qcodex`. These [example requests](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-cad/README.md#try-a-drawing-or-spreadsheet) use an empty drawing or sheet.

Approving **Open** starts the app. Before allowing live editing, check the window number and file. Use **Stop** to disconnect. **View** hands the drawing or sheet to you. **Undo** and **Redo** use the editor's own history. Save in the editor and reopen the file in Files to keep working later. Stopping desktop commands leaves the terminal's normal access to your Files in place.

## Release the drawing controls

Use the CADCraft and Desktop pins from the same parent as the qcodex pin. This viewer change uses the existing guest disk, private service, credit policy and model settings. The qcodex browser bundle supplies the terminal commands when a new terminal starts. Reopen qcodex and CADCraft on the new edition before testing.

1. In the CADCraft checkout run the web crate tests with `cargo test --locked -p cadcraft-web`. Use the pinned fonts and translations. Build from `apps/cadcraft-web` with `trunk build --locked --release`. Package the entry page, generated JavaScript, WebAssembly, snippets and notices with the matching source commit, source tree and file digests. Keep the generated WebAssembly outside Git.
2. Include this engine and the CADCraft account host when building the viewer. Use the viewer builder's external bootstrap, retain prior immutable assets and publish the new catalog and edition marker together. Never replace a file under an existing immutable hash. Check both viewer roots after the switch.
3. Test a rectangle and circle in a signed-in model-space drawing. Check count and coordinates, history, handoff, Stop during a queued edit, selection of a second window, and a DXF save and reopen. Test GridCraft entry and read-back separately. Verify that the two chat clients have gained no CAD command permissions. Keep the previous viewer, gateway root and header configuration available for one rollback under the shared lock.

## Assemble from source

1. Resolve the approved WebOS parent, the Desktop Git submodule and the full SHA-256 commit of `apps/qcodex` in `component-sources.json`. Check the published branch tips, all component pins and both current viewer roots. Preserve the live launcher catalog, including the Public Safety entries, Files integration, other apps, chat clients and protected previews.
2. Use the [guest recipe](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-desktop/guest/GUEST.md) with the pinned ARM64 base, runtime archive, CLI and notices. Rebuild the guest after any wrapper change. Verify the wrapper, disk and reassembled compressed pieces against the guest and runtime locks. Keep all generated outputs outside Git. Leave Terminal (ARM64) alone.
3. Use the viewer builder with `--terminal account-home --qcodex-inputs DIRECTORY`. Check the new qcodex bundle and all source digests. Retain previously published immutable directories and disk paths so older tabs still load. Follow [Public app caching and editions](PUBLIC-APP-CACHE.md) for the new edition marker and both header policies. Verify the profile, the two launch catalogs, existing previews and the digest of every file in the final release.
4. Prepare the matching `webos_qcodex` package and `scripts/run_development.py` for the signing gateway. Its balance callback must use the authenticated account's compute statement. Keep the guest and browser free of account credentials. The split signing process stays in accounts-only inference mode. The public Responses adapter and inference workers retain their own configuration.

## Rehearse and release

1. Run the component tests, including the large-request loopback test, the browser selection check, Desktop's qcodex and both chat regression suites. Verify the parent gateway and public cache tests. Confirm remote image references are rejected before key access. Check both the 8,192-token trial and 32,768-token funded paths, and the 512-token title default. A retry requires an exact zero-cost busy refusal and must stop on cancellation.
2. Use a synthetic account and disposable documents. Exercise app search, launch, two open documents, editor selection, text and cell read-back, PDF controls, Undo, Redo and GridCraft AutoSave. Test Stop, takeover, session change and an old link. Check the phone controls and Back to qcodex. Verify embedded image contents with a prompt that omits the answer. Compare request IDs and the CC panel against posted charges and check for open holds.
3. Under the shared deployment lock, verify current service paths, hashes and health. Back up the gateway configuration and its overrides, both viewer pointers, headers and the qcodex schema with a verified restore listing. Keep the original database recovery point and protected credentials available. Verify the rollback commands and both staged configurations before a switch.
4. Wait for a quiet window with no active signing requests, chats, generation or pending settlement. Recheck immediately before switching. Install the reviewed signing gateway first, then switch both viewer roots and the generated cache rules. Verify unauthenticated refusal, authorized access, edition, old asset URLs, served digests, health and the browser workflow. Clean up only the synthetic account data after reconciling receipts.
5. If a gate fails, keep the previous release active or restore both previous viewer pointers, header configuration and gateway override under the same lock. Recheck both roots, services, retained assets and the accounts-only setting. Preserve user files, conversations, credentials and posted receipts. Do not restore an old database over newer user activity.

Existing tabs can save work before choosing **Update** and **Reload now**. An old guest keeps its original 1 MiB envelope until the app is reopened on the new edition.
