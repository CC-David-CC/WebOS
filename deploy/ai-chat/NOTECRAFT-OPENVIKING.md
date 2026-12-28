# Selected NoteCraft pages in AI Chat

This review branch lets a signed-in person save a `.notecraft` notebook in
Files, choose it in AI Chat and select up to 12 named pages. The preview lists
page names only. Sharing uses the digest of the notebook that was listed and
requires an explicit selection. Markdown and visible HTML text are extracted
from selected pages. Other pages and hidden version history are excluded.
The current file limit is 4 MiB and selected text is limited to 50,000
characters. NoteCraft attachments and images are not sent to retrieval.

Selected pages receive distinct retrieval identities within the same chat
file grant. A new saved notebook revision is read on the next question. Its
prior source markers no longer resolve. If a selected page disappears, the
chat refuses that source until the person removes and selects it again. Pause
or removal stops future access. Earlier replies may retain quotations. The
notebook is read-only through this integration. The regular NoteCraft editor
continues to manage edits and saves.

This candidate covers AI Chat. Open WebUI uses a separate attachment path and
is not included. `document-access.sql` adds the page-selection column. Apply
it before starting the candidate gateway. The AI Chat application pin and the
gateway must be tested and deployed as a matching set. No production state is
changed by this branch.

For local checks, configure a disposable PostgreSQL service and run
`TEST_CHAT_FILES_SERVICE=<service> PYTHONPATH=scripts python -m unittest -v tests.test_document_access tests.test_notecraft_pages`.
The AI Chat component's `node --test webos/tests/*.test.mjs` checks the picker,
selection, navigation cancellation and existing chat controls.

The isolated integration test also exercises the real private OpenViking
worker, a pgvector database and the BAAI embedding service. Set
`TEST_REAL_OPENVIKING=1` alongside the worker credentials and test service.
It verifies retrieval of the selected synthetic page, exclusion of an
unselected private page, fresh indexing after an edit, refusal of stale
citations and refusal when an edit or revocation occurs during search. The
existing assistant integration and citation suites should pass with the
matching pinned dependencies. These checks do not constitute a live rollout.

On 27 December 2026 an isolated local run passed 23 backend tests, including
real OpenViking retrieval and the saved Open WebUI guide fixtures. The matching
AI Chat component and viewer registration passed 63 Node tests. A separate
check extracted only the chosen page from a synthetic notebook written by the
native NoteCraft CLI. These are local tests. A signed-in browser and production
rollout have not been exercised for this candidate.
