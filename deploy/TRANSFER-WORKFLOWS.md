# Testing Files, Ledger and Inventory

These commands belong to a signed-in desktop window. The desktop supplies its existing in-page command registry. No new network endpoint is required. In the desktop console, use `window.codiDesktopCommands.list()` to get the current app ID, window ID and command descriptors. Pass the exact window ID to `window.codiDesktopCommands.execute({windowId, command, args})`. A closed window, expired session or different account makes the operation unavailable.

| App | Command | Arguments | Result |
| --- | --- | --- | --- |
| Files | `inspect-folder` | Optional `query` containing up to 120 characters | Current directory, view revision, number of matches and at most 50 visible entries with name, path and directory flag |
| Files | `review-move` | Exact file `path` and numeric `revision` from inspection | Prompts the user to choose a destination and confirm. Cancellation returns `committed: false`. Success returns the moved file path with `committed: true`. |
| Ledger | `find-organizations` | Nonblank `query` of up to 120 characters | Match count and at most five accessible wallet names and organization references |
| Inventory | `find-transfers` | Nonblank `query` of up to 120 characters | Count and up to 20 visible transfers with reference, owner, origin, destination and status |

The searches use the same access-scoped listings and filters as their respective controls. A transfer search can combine several words. Entering a reference manually in Ledger is still supported. These commands cannot confirm a payment, authorize stock movements, select a Files destination, remove files or grant access. New agent requests must inspect the folder again after a refresh, cancellation or operation. Handle permission failures and stale revisions by reopening the appropriate workspace and inspecting it again. Never retry an unconfirmed mutation without checking its outcome.

## Reproduce the browser checks

Use a packaged viewer with its registry and the three package folders intact. Provide the corresponding Runtime command registry and a private evidence directory outside any published tree. The Python test requires Playwright with Chromium. For example, run the following from the parent repository.

    python3 tests/transfer_workflows.py VIEWER VIEWER/assets/desktop/command-registry.mjs PRIVATE_EVIDENCE soft 390

Repeat in gpu and soft modes at 390 and 1366 pixels, and in soft mode at 820 pixels. The test checks the reported renderer and rejects external requests. It mounts real browser packages with synthetic services. The fixture checks canceled and confirmed file movement, authorized wallet search, fee review and a single simulated payment. It creates two inventory locations, rejects a corrupted project, reopens the correct saved revision, searches visible transfers and starts a plan. Narrow windows also exercise tool search, Escape, opening a team dialog and returning to a wide layout. The command checks include a change of account and a closed window.

## Release limits

The guest Files workflow was also checked through the actual desktop using a browser-local preview. It created a folder, uploaded a file, cancelled and confirmed a move, closed and reopened Files, and downloaded matching bytes. Live registered-account and physical phone checks remain separate. Keep payments and stock changes in isolated rehearsals.
