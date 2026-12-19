# Free request slots when a reply has finished

WebOS limits an account to four active requests. The service counts requests from all its API keys, including qcodex and chat. A busy worker can separately return HTTP 429 with `tier_busy` even if the account has free slots. The response carries `Retry-After`.

A reservation sets aside credits. It can remain open after a model finishes, for example when the worker needs to verify the number of tokens from a second pass. A terminal meter order ends the request's use of a concurrency slot. The reservation stays in the ledger until settlement. Replaying an idempotency key cannot create another charge.

Every regular recovery pass also checks metered requests that have waited over three hours without a grant. Recovery locks the request and order, skips rows with a competing owner and retires only ungranted work. The grant path checks the same locks and the terminal state. An old timestamp cannot cancel an authorized worker or settle an unresolved charge. Startup recovery retains its existing exclusive ownership requirement.

## Reproduce and verify

Use a disposable local PostgreSQL clone named `webos_qa_...` with the inference and ledger migrations, a live test tariff for `qwen4-llm-49-gpu` and two funded synthetic accounts with test keys. Set `TEST_INFERENCE_SERVICE` to its local libpq service name. From the repository root run

```sh
PYTHONPATH=scripts python3 -B tests/inference_slot_recovery.py
```

The test uses local fixtures and no model traffic. It creates four completed replies with unclassified counts. Before the change, all eight concurrent attempts fail. After the change, four run and four see `account_busy`. The test checks the held amounts, two-account isolation, duplicate receipts, a locked dispatch, a late grant, and recovery on each side of the three-hour threshold. Discard the clone afterwards.

## Deploy

This is a service-only change. There is no database migration, viewer edition change or tariff update. Some installations include the conditional fleet-job binding in `Store.admit`. Apply only the store diff to the verified running source and preserve that binding and other local extensions. Test the resulting module against a disposable clone before deployment.

Hold the shared WebOS cutover, chat routing and inference rollout locks. Save the current module and service configuration, verify their digests and rehearse restoration. Require an idle gateway, check again for new arrivals and restart only the inference service. Verify the running module digest, authentication, catalog, a small paid response and a single matching settlement. Restore the saved module and configuration and restart the same service if activation fails. Do not change the ledger to roll back code.
