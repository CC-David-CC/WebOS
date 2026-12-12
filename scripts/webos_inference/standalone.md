# Running the inference API separately

A desktop deployment can interrupt a long model request if the same process
serves both applications. The standalone role owns the six inference routes,
worker authorization, receipt listener and recovery loop. The desktop keeps
account key and history management through its existing database service.

## Process settings

| Setting | Desktop | Inference |
| --- | --- | --- |
| WEBOS_INFERENCE_ROLE | management | standalone |
| WEBOS_INFERENCE_PGSERVICE | existing account service | same service |
| PGSERVICEFILE | existing file | same file |
| WEBOS_INFERENCE_HTTP_PORT | unused | private loopback port, for example 38555 |
| WEBOS_INFERENCE_METER_PORT | unused | existing worker control port |
| WEBOS_INFERENCE_UPSTREAM | unused | private router URL |
| WEBOS_INFERENCE_WORKER_GROUPS | unused | deployed worker manifest |
| WEBOS_INFERENCE_METER_MANIFEST | unused | deployed tariff and slot manifest |

Use the same Python environment and service identity as the existing API.
Install this package under a stable versioned directory and run
`python -B -m webos_inference` from its parent. Supply the router credential
and all dispatch and slot credentials named by the meter manifest through
systemd's credential directory. Keep credential values and local manifests
out of the repository. Use a service with failure restart, boot activation
and a stop timeout longer than the 920-second HTTP shutdown period.

Both HTTP and meter listeners bind to loopback. Set the Responses bridge's
`WEBOS_INFERENCE_HTTP_PORT` to the same HTTP port. Route only the following
paths through the new HTTP listener, retaining the existing forwarded
address handling.

- `/v1/models`
- `/v1/chat/completions`
- `/v1/worker-placement`
- `/v1/tip-queue`
- `/v1/goal-usage`
- `/v1/chat-cache`

Keep `/v1/responses` on the separate Responses translation socket. Keep
the meter listener private and preserve its existing authenticated worker
links. The public API address and account keys stay the same.

## Switching and recovery

1. Record the active configuration, bridge version and code paths for
   rollback. Pause new inference submissions. Wait for all running jobs
   and unsettled meter orders to drain.
2. Load this package in the desktop process with the management role and
   restart the desktop. Verify its health and account controls. The embedded
   HTTP routes and meter must be inactive before starting the standalone
   process. Only one service may perform startup recovery for the ledger.
3. Start the dedicated service. Verify authentication, current tariff and
   listener ownership. Switch the six paths and the bridge, then enable the
   service at boot. Reopen submissions and check both JSON and streaming
   requests with a test account. Check each turn's usage and settlement.
4. To roll back, drain again, stop and disable the standalone service, then
   restore the original embedded configuration, bridge and routes before
   reopening traffic. Keep the database and receipts.

An installation that leaves the role unset continues using the embedded
API. A desktop-only restart in the split setup leaves both inference
processes running. Schedule upgrades of the inference service itself after
paid requests have drained.

## Checking CPU reuse

A free status request to `/v1/chat-cache` can return `cpu_ram` for the
latest automatic GPU save. The API probes idle readers in that machine's
CPU group. The response gives the turn, worker, number of readers checked,
total readers and the largest observed token counts for each prefix.
`parent` covers the GPU save. `btw` and `branch` each count additional
instructions for their own type of question. They may live on different
readers. A partial check cannot rule out a warm copy on a busy reader.
These probes neither load a checkpoint nor reserve a worker.

After an inference restart, dispatch checks the selected group's readers
again before choosing an idle slot. A reader verifies the checkpoint and
the actual instructions before reuse. Inspect the completed turn's receipt
to confirm which tokens came from RAM, disk or new evaluation.

The free CPU preparation quote includes a separate `branch` offer when a
read-only fork fits. Its hold covers up to 1,151 new instruction tokens.
An authorized preparation checks the quoted turn, file version, tariff
and CC limit. It generates no model output. A verified duplicate settles
at zero. Interrupted requests may still incur charges for measured work.

### Optional per-request CC ceiling

Apply `013_request_ceiling.sql` as the migration role before enabling clients
that send `webos_max_cc`. The API accepts an integer between 1 and 2,400,000
on a metered chat completion. It binds the limit to the request fingerprint
and retains it on the meter order. It strips this field before model dispatch.
The worker still asks for a grant using actual token limits. A grant above
the client ceiling rolls back the reservation savepoint, records an
insufficient-credit refusal and never grants execution. A ceiling covers
one request. Multi-round agents and checkpoint transfers have distinct
orders. Use turn usage and transfer receipts for reconciliation.

A request without the field follows the existing path. For rollback, drain
accepted jobs, restore the previous API and leave the nullable column in place.
An older API rejects capped requests as unknown parameters. Do not strip
the field and resubmit them.

For changed-region GPU preparation the receiver checks space for the parent
extension and a protected copy before the GPU job starts. Capacity can change after this
check. Recheck the installed generation at use.
A posted changed-region transfer status includes `present` when available.
Only true authorizes reuse of that exact generation. False means missing
or retired. Null means the receiver could not confirm availability.
