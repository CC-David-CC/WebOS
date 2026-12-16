# Standalone admission cancellation

The package in this directory runs the account API, metering listener and private chat socket in one process. The baseline at `bb7a6e4f27ab5e019198aa0bf7eeca1e1d7517d3` matches all 16 Python modules in the running service namespace on 16 December 2026. The separate embedded development server lives under `scripts`. For the standalone catalog use the authenticated `GET /v1/models` response for exact group IDs, vision, availability and current metered prices. A group such as `qwen4-llm-49-gpu` identifies a specific host and processor.

## Ownership and cancellation

The public API registers an owner before starting admission. Fleet cancellation can therefore find a task even while the transaction returns a committed request. Conditional closure of an unbound job resolves the complementary race. Generation runs inside its registered owner. Cancelling a task before its first instruction leaves no database row.

The private chat and public API both join the executor future to learn whether admission committed. Pending cancellation finalizes only a newly owned running row and prevents its dispatch. A failed commit remains the authoritative exception, including when cancellation arrives at the same time. Never repeat a submission automatically after a database error. Check the existing request or job receipt. A task that was persisting a reply joins that operation before propagating cancellation.

A worker grant still requires the existing signed usage or retirement evidence. A lost acknowledgement is insufficient evidence for a refund or a second execution. Recovery reconciles persisted work. This change introduces no queue, new billing rule, migration or worker configuration.

## Offline verification

From this directory with aiohttp and psycopg installed, run

    python -B -m unittest discover -s tests -v

The optional PostgreSQL suite requires the disposable WebOS meter lab, its two funded synthetic identities, a local role with CREATEDB, and its Unix socket. In a shell with the lab environment loaded, run

    PGHOST="$LAB/socket" PGPORT=55433 python -B tests/check_postgres.py

The runner clones the local test database, rejects TCP connections and removes the clone on exit. It exercises real Store, chat, fleet, metering and Ledger code with synthetic upstream and signing fixtures. It supplies a minimal fleet table where the lab lacks that schema. Recovery runs a fresh Store against persisted state. Cache coverage checks owner-specific namespace and stored results. Live worker memory, supervisor restart and production schema grants require separate verification.

## Release boundary

Review only `__init__.py`, `admission.py`, `chatlink.py` and `fleet_jobs.py` relative to the baseline. Preserve all original paths, grants, metering, model manifests, credentials, routes and worker settings. Before restart, verify all baseline hashes in the active namespace, service-user access, the deployment lock, a tested idle admission fence, zero unsettled work and an independent host-local rollback path. Never start two owners. A quiet snapshot alone cannot exclude an arrival. Restore the original module set on import, socket, health or receipt failure after establishing that the candidate has stopped and all admitted work has drained. Deployment requires its own drain review.
