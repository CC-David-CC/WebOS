# Worker discovery and saved side jobs

Use the WebOS account key over HTTPS for all requests. Read the
`webos` object in each `GET /v1/models` entry. Schema 1 identifies a
worker by host and processor. It reports hardware, context and output
limits, image support, maintenance, slot count, checkpoint and transfer
capabilities, job support and per-1,000-token prices. Slots describe
configured capacity. They do not promise that a reader is currently idle.
Only offer active groups. Leave operators in control of the manifest and
tariff. A new group needs its own deployment, working meter and rate.

## One question

The CLI creates a read-only child with `thread/fork` and verifies its
last inherited turn. Its workspace stays with the app server. The user
can choose a GPU side question or a short CPU answer. A GPU can charge
for rereading the entire conversation.

A CPU must have a compatible automatic checkpoint for the chosen GPU turn.
Use [copy quotes and receipts](transfers.md) for another host. After copying,
get a new user decision before starting a paid warm-up or answer. Quote
preparation separately with `quote-cpu` and the target CPU model. A signed
branch quote covers its instruction limit and temporary wallet hold.
Local `/btw` preparation uses a different instruction template. The
existing worker meter charges actual work. Storage has no recurring charge.

The following operations use `POST /v1/chat-cache` with JSON. Every action
requires the parent `thread` UUID. Job lookups also require the original key.

| Action | Other fields | Result |
|---|---|---|
| `begin-job` | `job` child UUID, `turn` GPU turn UUID, `target` model ID, `kind` | Reserve the selected generation. No model invocation. |
| `jobs` | None | Latest 40 jobs and transfers for this parent, without answer text |
| `job-status` | `job` | State, charge, token counts and retained answer for a completed inference |
| `cancel-job` | `job` | Release a waiting job or request cancellation of running inference. Poll for settlement. |

Kinds are `cpu` and `gpu` for saved questions, `warm` for saved CPU instructions
and `btw` for local terminal preparation. For a saved question use the child's
UUID for the Qcodex thread, its own turn UUID, and the original thread as
fork parent. Use the existing read-only branch boundary for CPU. For a
terminal preparation use a fresh child UUID and the existing signed
`qcodex_prepare` order. A registration alone cannot run a question.

Once WebOS accepts the metered request it collects the response independently
of the client connection. Reconnect with `job-status`. A closed client may
lack the answer in its own app-server history. Deleted transcripts remove
the answer from the API as well. Job lookup never replays a prompt. A new
turn in a reopened branch is a separate request. A service restart can
interrupt generation. Use the final receipt to distinguish an interruption
from a completed job. Unconfirmed charges can settle later.

## Deployment

Install the compatible CPU readers before enabling jobs. Apply
`011_fleet_jobs.sql` after the checkpoint route migration, then
`fleet_grants.psql` with the dedicated API role. Set
`WEBOS_INFERENCE_FLEET_JOBS=1` on the inference service. For a planned
restart, drain running requests, unsettled orders and held copies first.
Disable this setting to stop accepting new registrations. Keep the
migration and original receipts during rollback.

CPU readers verify control signatures, scope and file generation. A
temporary worker file is shared for the same generation until the last
release or expiry. It counts against the original disk budget. There are
at most four unclaimed registrations per account and a 30-minute lifetime.
A changed or missing source can fail a quote or registration. Never buy
a substitute checkpoint on the user's behalf. PostgreSQL holds the job
metadata, request and settlement records. KV files remain on the workers.
