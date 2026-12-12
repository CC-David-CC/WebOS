# Metered PCC copies to a second CPU

Use the standalone inference API, Qcodex 0.174.8 and a transfer-capable
PCC reader on each CPU slot. Adding a group profile enables the feature.
Ordinary completions, branch creation and cache inspection never buy a copy.

## Operator setup

1. Apply `008_checkpoint_transfer.sql` and `010_checkpoint_routes.sql`
   after the metering migrations. Install `transfer_grants.psql` with the
   same dedicated role as the meter. Test the ledger contract in an
   isolated database with the wallet schema before deploying.
2. Set each reader's `PCC_TRANSFER_BUDGET_BYTES` to the shared pool
   budget and `PCC_TRANSFER_MIN_FREE_BYTES` to the free-space floor.
   The CPU group needs the existing authenticated links and a
   `transfer_profile` matching its GPU writer, either `cuda` or `p4`.
   The first slot handles transfers. Every slot reads the same index.
   A busy transfer slot can temporarily block an inspection or copy.
3. For a pilot, set `WEBOS_INFERENCE_TRANSFER_OWNERS` to a space-separated
   allowlist of account subjects. If unset or empty, all authenticated
   accounts may use configured groups. Keep account identifiers and
   credentials out of source control. Configure only qualified hosts.
4. Drain unsettled meter orders and held checkpoint moves before upgrades.
   Keep the dispatch and slot identities and signed links during recovery.
   Preserve the receiver's local receipt database even when temporary
   files are evicted. Resolve transfers before retiring a receiver.
   Keep the additive ledger tables on rollback.

## API contract

POST a small JSON request to `/v1/chat-cache` using the normal API key.
Use the original GPU thread UUID in every request. The target is a
different machine's named CPU group.

| Action | Additional fields | Effect |
| --- | --- | --- |
| `quote-copy` | `target` | Verify the latest automatic text save, check space and quote the full payload. An existing copy returns `ready` at zero cost. |
| `copy` | `target`, `job`, `quote`, `expires`, `max_cc` | Recheck the signed offer and limit. Only the first authorized reservation sends data. |
| `copy-status` | `job` | Read the original receipt for this account, API key and thread. |
| `quote-cpu` | optional `target` | Price preparation on the selected CPU using the previously delivered copy. |

The offer expires in five minutes. The charge is 1 CC per MiB rounded up
once on successful delivery. An exact repeat reports the original charge.
The fee is separate from preparation, restore and inference. A held
operation can still settle. A released operation has no transfer fee.
Use a fresh quote for a new attempt. The current route relays a full
checkpoint through the gateway's private worker links. Billing counts
that payload once. The API never accepts a checkpoint file or filesystem
path from a client.

The receiver verifies the SHA-256 digest, original writer profile and
native PCC checksum and structure before publishing the file. The gateway
requires the receiver's signed result. If the result is missing, recovery
checks for a durable receipt and prevents a late arrival before releasing
a failed transfer. If the receiver is unreachable, the hold remains pending.
Only posted routes are eligible for a CPU restore. The reader still checks
the exact prompt prefix. Neither lookup nor restore buys a replacement.

The disk inventory returns a temporary copy with `transferred` set to true
and the original turn ID. The `replica_ram` entries report distinct CPU
groups. A clear request covers every verified temporary copy in its preview.
If a removal acknowledgement is lost, one read-only check can verify absence.
Named tips and chat history are preserved. GPU imports, differential transfers
and migration of the app-server transcript are outside this endpoint.
