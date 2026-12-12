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
