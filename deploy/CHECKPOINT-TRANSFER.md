# LAN transfer preview

This migration is staged. The live inference API does not expose a checkpoint transfer endpoint.

A move to another host costs 1 CC per MiB of checkpoint payload, rounded up once. Count the actual changed regions or patch when both ends already hold an authenticated common parent. Exclude protocol overhead. Local processor selection has no LAN fee. Use the existing token tariff for restore, preparation and inference work. Moving a transcript and sending a checkpoint are separate operations.

| Measured payload | Bytes | Move fee |
|---|---:|---:|
| Full 320,000-token checkpoint | 5,829,874,588 | 5,560 CC |
| Full 131,072-token checkpoint | 2,497,184,668 | 2,382 CC |
| 25-token extension of that checkpoint | 93,552,660 | 90 CC |

Only the trusted transfer coordinator may call the database functions. The migration grants no public access. The coordinator must authenticate the user, verify checkpoint ownership and processor compatibility, compute the exact plan, present the price and get an explicit choice before reserving a move. When the plan changes, request a new choice. Never silently retry with a full copy or send a prompt to a different machine.

1. Call `hold_move` with a stable request UUID, the authenticated key and owner, canonical host names, expected reconstructed digest, payload bytes and approved fee. Only the `start` result authorizes transmission. Other results report an existing operation.
2. Verify the authenticated destination receipt against the job, host, bytes and digest. Call `finish_move` with verified true to post once. A duplicate successful receipt returns the closed status.
3. Release failed and cancelled moves with verified false. Recover held operations by reconciling the destination before retrying. A fresh operation after failure needs a new UUID.
4. The preview and isolated SQL tests do not authorize a production rollout. A live coordinator still needs durable recovery and authenticated peer receipts.

## Same-host preparation in the isolated API

A worker group needs both signed metering and the explicit `checkpoints` manifest flag. Maintenance takes precedence. No live group was enrolled. Migration 009 follows 008. The ordinary reservation rule stays in effect when the order has no preparation limit.

For the qualified text profile, use the existing authenticated chat completions route and a distinct stable idempotency key per operation. The lab uses non-streaming greedy requests with thinking off. The account comes from API authentication. The cache namespace is an HMAC of the owner and host. The dispatch also binds the action, normalized input, requested model and output limit. Clients cannot select an internal cache namespace. An account with a different key can reuse its own prior work. Changing hosts requires a separate transfer decision.

| X-WebOS-Checkpoint | Work performed |
|---|---|
| `record` | GPU generates the original answer and saves its state. The isolated worker starts cold. |
| `prepare` | GPU restores the parent and saves the instructions common to independent side questions. Use a one-token authorization limit. No answer token is generated. |
| `continue` | CPU or GPU requires a compatible checkpoint on the chosen host. A miss returns HTTP 409. |

Preparation requires a separate opt-in and the `X-WebOS-Prepare-Max-CC` header in whole CC. This cap applies to one preparation. The wallet hold cannot exceed it. WebOS signs the cap and the active tariff's conservative restore and fresh input rates. The worker uses these to require enough prefix reuse before loading the GPU. An insufficient prefix releases the hold. A cap change requires a fresh idempotency key. The meter independently enforces the spending ceiling at settlement. The original answer, preparation and each continuation have separate signed receipts and the existing per-worker tariff. There is no LAN fee.

The current lab relay runs through SSH to separate GPU and CPU processes. No public router enrollment, image-state support or general sampling support is implied. The production router must preserve the signed fields, handle disconnects, keep the worker outbox across restarts and enforce compatible host-local cache access. A cold restart of the isolated GPU is required before another unrelated parent.
