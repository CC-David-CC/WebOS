# Approving a command for an open document

An approval belongs to the open document, the app window, the signed-in
session and one chat turn. The review shows the current path or draft,
the operation and any proposed paragraph, sheet or cell. Check the path,
especially when two windows have the same filename. Cancel leaves the
document alone. Changing files invalidates a prior offer, even after
returning to the original path. Request a fresh list in the current chat.

The two chat clients share Desktop's review. Document Editor can return
bounded plain text after approval. Spreadsheet can return workbook
metadata or a reviewed cell. An approved change edits the open buffer.
Saving the result remains a separate action. Text can report file metadata
and review a separate copy where its tools are available. Text asks for
the name in its own dialog. Once it switches to that copy, the old
command can report a successful commit without disclosing the new
document binding. WordCraft uses its separate file ticket.

## Compatibility and privacy

A mounted editor supplies a private AbortSignal for the current document.
The registry maps this lifetime to an opaque token. Desktop retains it
locally, checks it against the mounted view at approval and dispatch,
and checks again before releasing results. The command list carries no
document tokens, paths or worksheet names. A literal integer 1 in the
top-level documentConsent field tells both brokers that the host
supports bound reviews. This flag only negotiates compatibility. It
cannot grant permission or replace the ownership and thread checks.

Older tabs may stop offering these three editors. Keep any drafts safe
and reload WebOS to use them. Other tools keep their original snapshot
indexes, including Files and Weather. Deploy the service filters first
and leave them in place during a viewer rollback. Drain pending tool
requests before restarting either service. Preserve the open sessions,
independent histories, storage rules and inference configuration.

## Offline checks

Run the Python tests for assistant browser tools and explicit Files review
with scripts on the import path, then run webos/commands.py from the
Open WebUI checkout. Run the runtime registry and Desktop document tests,
then tests/assistant_documents_browser.py and tests/assistant_files_browser.py
with Playwright. Set FILES_VIEWER to the assembled viewer root. FILES_OVERLAY
can point at a sparse candidate over that root. The transport and account
are simulated. The editors and both chat wrappers are assembled bundles.
These checks make no model requests.
