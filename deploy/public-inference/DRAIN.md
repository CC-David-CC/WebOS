# Standalone graceful drain candidate

Isolated Linux design over e6c1f9f8027ef7866752f1ea564cc153208d1adc. No release, service configuration, ingress, migration, worker or billing changes. The existing application keeps its normal behavior when WEBOS_INFERENCE_DRAIN_DIRECTORY is absent.

## Contract

In managed mode this variable names a dedicated local absolute directory without symlinks, owned by the service UID, mode 0700, under a trusted parent. The directory must be stable across cooperating instances. The service takes an exclusive nonblocking directory lock before startup recovery through listener cleanup. Startup is paused on every boot. An unsafe directory, competing owner, unexpected socket file or bind failure fails startup. Linux /proc/self/fd and SO_PEERCRED are required. No client route grants control.

The management socket drain.sock in that directory uses mode 0600 and accepts only the service UID or root. A separate trusted local supervisor would send one ASCII line per connection and read one JSON line. The supported lines are

    status
    drain <epoch>
    resume <epoch>

Use the random epoch from the preceding status or transition result. Each successful change rotates the epoch, including an already-paused drain. A repeated, malformed, stale or shutdown-time transition is refused. No implicit resume on deadline or disconnect. A lost reply is ambiguous. Read status again before deciding what happened. The gate stays in its last state if the controller disappears. Require a single authorized supervisor. A new explicit resume may reopen admissions on the still-running original instance to abort maintenance. There is no timer, watchdog or automatic restart in this change.

The admission boundary is the final synchronous open check on the event loop, before preparation, worker probing, mutation and Store.admit. Authenticated public completions check again after reading and normalizing the body. Private execute checks after signed envelope verification. Cache and fleet check after command parsing. A request which crossed its boundary before drain can still commit and consume its normal grant while paused. Existing work must be allowed to finish. New submissions receive HTTP 503 service_draining and Retry-After 5 with no new worker dispatch or hold. The delay is a hint, not a completion estimate. Only this specific pre-admission response identifies a refusal. Reconcile ambiguous client failures by key, without automatic replay.

New generation including continuation, private execute, fleet registration, copy/quote/prefix, cache preview/clear and receipt deletion are paused. Keep reads, cache status, job status and cancellation, private cancellation, receipt retrieval, signed meter authorization and settlement, and recovery available. A pre-existing unbound fleet registration blocks idle until cancelled or expired. Submitting a new generation for it is deferred while paused. Status checks can still contact a worker or retire a stale pointer. No new permission or account route was added.

## Interpreting status

Require paused, idle, stable, no error and unchanged epoch. Handlers, meter callbacks, reconciliation, registered pending tasks, active transfers and private tasks are observed around a single PostgreSQL snapshot of request statuses, open meter orders, checkpoint holds and live unbound fleet jobs. Reads and late bodies may keep the observation busy. Database failure, unknown request state and activity across the observation prevent idle. The result is a point-in-time observation. It cannot certify proxy sockets, detached threads, unrelated ledger holds, workers, delayed callbacks or a future scheduler. Check these independently. A future queue must account for admitted owners in api.pending and durable outstanding queue work in drain.outstanding before release.

## Verification

Run from this directory in the isolated backend Python environment.

    python -B -m unittest discover -s tests -v
    PGHOST="$LAB/socket" PGPORT=55433 python -B tests/check_postgres.py
    PGHOST="$LAB/socket" PGPORT=55433 python -B tests/check_drain.py

Both database suites require the disposable lab described in ADMISSION.md. The new suite exercises real aiohttp public, Unix dispatch and signed loopback meter routes with local synthetic replies, a disposable PostgreSQL clone and native Store. It controls clear, copy and begin-job handlers with stubs. No remote worker, CPU generation, public ingress, browser retry mapping, systemd or actual service restart. Sixteen unit tests and both database suites passed. Three local managed runs saw 16 concurrent refusals in 26–32 ms total and simulated tariff startup failure through same-version in-process listener restoration in 13–16 ms. These measurements exclude real deployment, warmup and the time for accepted work to finish. The parent test_inference suites target the separate embedded scripts package. All 25 pass with that package. Forcing those imports against standalone encounters the same six errors and one failure on both the baseline and candidate due to differing APIs and tip behavior.

## Release boundary and rollback

First installation remains blocked. The existing process has no admission gate and does not participate in directory locking. A temporary PostgreSQL session lock missed cache deletion and permitted queued requests to resume on controller loss. Defer bootstrap to a separately approved maintenance plan that quiesces both transports and existing sessions or installs an independently verified persistent ingress gate. Verify every client route and preserve callbacks. The candidate cannot provide its own first installation guard.

For a future managed handoff require fresh idle observations, independent ledger and transport evidence, verified process retirement, pinned builds and a host-local recovery supervisor. If work remains or a deadline approaches before stop, leave the original owner intact and abort maintenance. Never force termination or overlap owners. Start a replacement closed, verify both sockets, metering, imports and health before explicit resume. On failure verify full exit before restoring a known compatible pinned build, also closed. A legacy rollback still needs external isolation. If the controller fails after stop, this code alone cannot restore availability. No outage bound, zero-downtime guarantee or live approval follows from this rehearsal.
