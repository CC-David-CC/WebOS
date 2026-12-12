# WebOS inference API

Open Account Management and choose **API keys**. Create a named key and copy it
when it is displayed. Use it as an OpenAI bearer key with the base URL
`https://api.ksu.codes/v1`. Call `GET /models` to list the nine named worker groups. Send text messages
to `POST /chat/completions`. Standard SSE streaming is available with
`"stream": true`. Pass `"stream_options": {"include_usage": true}` to receive
the backend's token counts in the stream.

For image input, select the GPU group on llm-49, llm-60, llm-79 or monitor-middle and send an array in a user
message's `content`. For example, replace `BASE64` with the encoded file bytes:

```json
[{"type":"text","text":"Describe the picture."},
 {"type":"image_url","image_url":{"url":"data:image/png;base64,BASE64"}}]
```

Responses clients can send `POST /v1/responses` with the same bearer key.
Supply the full conversation as `input` and use `store: false`. The shared
translator supports JSON, SSE, reasoning, embedded images on vision groups,
and client-executed function tools. Caddy supplies the ingress IP. Every model
turn uses the existing Chat Completions admission and billing path, including
account concurrency, worker placement, idempotent replay and the request ID.
Install the [shared translator](https://github.com/CC-David-CC/litellm/tree/webos/integration/webos)
on the gateway host before enabling the Caddy route.

The gateway accepts embedded PNG, JPEG, WebP and GIF images. Each request
allows up to 64 images totaling 128 megapixels within a 128 MiB (134,217,728 byte)
JSON body. An individual image may contain up to 64 megapixels. The body limit
includes base64 image data, conversation history, and tool definitions. Image
parts keep their order and are saved with the transcript.
The private pool gateways allow 160 MiB on the forwarding hop so that LiteLLM's
serialization and additional fields fit when a client submits 128 MiB.
Input character counts measure text. A CPU or R730 group rejects image input before
billing or capacity routing. A busy group returns HTTP 429 for ordinary requests.

For native function calling, send Chat Completions `tools` entries with
`type: "function"`. A reply can contain several `message.tool_calls`.
Run the selected functions in the client, append the assistant message,
and send one `role: "tool"` message per result with its `tool_call_id`.
On vision groups, a matched tool result may contain embedded images using the
same content parts and request-wide image limits as user messages.
In streams, assemble argument fragments by `delta.tool_calls[].index`.
Each model turn is metered, including one that requests a tool. Retrying that turn with the same idempotency key replays its call IDs
and arguments. Clients should deduplicate tool execution by call ID.

Qwen4 workers default to thinking off. Set `reasoning_effort` to
`off`, `low`, `high`, or `xhigh`. `none` is an alias for `off`.
The API also accepts Qwen's `chat_template_kwargs` form. Pass
`preserve_thinking` (default true) and earlier assistant messages with
`reasoning_content` to carry reasoning into a later turn. In SSE, collect
`delta.reasoning_content` and `delta.content` separately. Both consume the
completion token budget and a short cap can end during reasoning.

Set `max_tokens` or `max_completion_tokens` from 1 to 32,768 to choose the output budget for a reply. When omitted, the metered API budgets up to 32,768 output tokens, subject to the remaining context. A smaller explicit limit reduces the credit the wallet must have available.

Thinking requests default to temperature 1, top-p 0.95 and presence penalty 0.
With thinking off the defaults are 0.7, 0.8 and 1.5. Both use top-k 20,
min-p 0 and repetition penalty 1. Explicit sampling values take precedence.

The API reserves enough CC for the eligible workers' maximum input and output cost. It settles measured work on the serving worker, releases unused credit and charges zero transfer fees. Account Management shows the amount and request ID in **API keys → Request history**. Each payment has the ledger reference `gpu:<id>`. [Live worker speeds, prices and cache charges](../INFERENCE-PRICING.md)

Choose a host and processor such as `qwen4-llm-49-gpu`. The four speed selectors have been retired. A saved-tip request waits for capacity on the selected group. Use `Idempotency-Key` to retry an ambiguous request. A retained completion replays with its original charge and tool call IDs.

Use `qwen4-r730-gpu` for the three Tesla P4 slots and `qwen4-r730-cpu` for the four CPU slots. The router balances work within the chosen group.

## Live worker groups and receipts

Set `WEBOS_INFERENCE_WORKER_GROUPS` to the same deployment manifest used by the router. The meter manifest's `models` array must contain exactly the group keys. Retain the slot IDs, worker credentials and rate card when migrating. Drain inference before switching both services together. Verify the nine IDs in discovery and the deployment IDs on successful calls.

The public model listing returns the nine host and processor groups. Entries with `webos.kind` set to `worker_group` include a slot count. Slot counts describe configured capacity. Check service health separately. A named group pins admission to its host and processor. The GPU and CPU groups on one host have separate queues. A normal QCodex side question stays on the original selection.

The metered gateway requires database migrations `004_worker_placement.sql` through `007_public_meter_policy.sql`, a loaded versioned tariff and the gateway role grants in `meter_grants.psql`. Its systemd credentials identify the private worker callback listener, the dispatch signer and each authorized slot. Each public group must cover all its eligible slots. Production uses tariff `qwen-groups-20261210-v1`. Once active, an incomplete configuration stops admission before compute. An older gateway can resume the flat tariff only after an explicit database policy change.

The owner can retrieve settled totals with `GET /v1/goal-usage?goal=UUID` or with both `thread` and `turn`. Receipts count settled jobs once and include pending jobs separately. Operators can compare a worker's native process and request IDs to the signed meter order. Inspect `meter_diagnostic` alongside open holds when a receipt is delayed or its counters disagree with the response. [Rate card and rehearsal results](../INFERENCE-PRICING.md)

An interrupted metered worker can leave a signed checkpoint of work it had
already performed. A later final receipt must identify the same native process
and request and cover the observed token counts for each source and for
accepted output. A disagreement keeps an unsettled reservation open for a
corrected receipt. A disagreement reported after settlement is recorded for
review.

If the slot confirms its execution died before saving a final receipt, its
signed retirement record closes the order at 0 CC and releases the entire
hold. The journal retains the partial counters for diagnosis. When a final
receipt was saved and delivery was interrupted, the outbox retries it and
the wallet settles it once. A client cancellation during generation settles
the worker's final cancellation counters.

## Service configuration

Run `traffic.sql` with psql against the production database for last-hour
counts by client IP and a separate count of requests with unknown addresses.
PostgreSQL records the first admission of each request. An idempotent replay
keeps the original address. Closing the account clears the stored IP.

Caddy records HTTP attempts on the API hostname in
`/var/log/caddy/public-inference.json`, including model listings, replays,
and rejected requests. The log rotates daily or at 10 MiB and retains up to
seven archives for seven days. It omits headers, request URIs, and bodies.
The operation field identifies the public endpoint. HAProxy supplies the
peer address via PROXY v2 to the loopback Caddy listener. Caddy overwrites
`X-Forwarded-For` with that address before forwarding to the application.

Apply `schema.sql`, `002_retry_capacity.sql`, `003_client_ip.sql`, and `grants.psql` from
`scripts/webos_inference/` to the ledger database with the dedicated application role. Set `WEBOS_INFERENCE_PGSERVICE`
to its libpq service name. Set `WEBOS_INFERENCE_UPSTREAM` to the private
LiteLLM base URL including `/v1`. Load a separate router bearer credential as
`inference-router-key` using systemd credentials.

Deploy the backend with the inference module and publish the Account
Management app package. Configure Caddy with `site.caddy` using the existing
loopback WebOS listener. Keep one WebOS process serving this API so startup
recovery can distinguish abandoned requests. Flat-rate recovery releases
unfinished holds and settles stored completed replies. Metered recovery waits
for the worker's signed evidence on a granted execution.

For Strata workers using the fixed two-pass profile, apply
`strata-two-pass.patch` to the serving frontend before switching the profile
from `pcc_fixed_two_pass_no_thinking` to `pcc_fixed_two_pass: true`.
Use `reasoning_effort: "none"` and `loop_direct_t1: false` with the loaded
two-pass adapter. This keeps two passes active at every effort level.

### Qwen4 llm-60 GPU image reader

The RTX PRO 6000 Blackwell worker uses the CUDA build of Strata's image reader.
From the deployed Strata source tree, build for compute capability 12.0:

```sh
cmake -S terminal/tools/vision -B build-vision-cuda -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DSTRATA_PORTABLE=OFF -DSTRATA_VISION_CUDA=ON \
  -DCMAKE_CUDA_ARCHITECTURES=120
cmake --build build-vision-cuda --target strata-vision
```

If `nvcc` is outside `PATH`, pass `-DCMAKE_CUDA_COMPILER=/usr/local/cuda/bin/nvcc`
when configuring. Use the matching [BF16 projector](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/blob/252c8a4e6592fd0e6e9a603f0230eb55eddcbe5c/mmproj-BF16.gguf)
with SHA-256 `db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e`.
Set this section in the worker profile, substituting the three absolute paths:

```json
{
  "vision": {
    "exe": "/path/to/build-vision-cuda/bin/strata-vision",
    "mmproj": "/path/to/model/mmproj-BF16.gguf",
    "model": "/path/to/model/trunk40.gguf",
    "gpu": true,
    "threads": 4,
    "max_tokens": 300,
    "elastic": false
  }
}
```

This keeps the reader resident and budgets 300 visual tokens per picture.
Install the Pillow version pinned in `deploy/backend-requirements.lock` in the
worker's serving Python environment for WebP decoding. The worker can run
with `--offline` because clients embed the image bytes. After restarting,
check that `/health` reports `images: true`, submit an image to the worker,
and confirm that `nvidia-smi` lists the `strata-vision` process.

### Qwen4 slow and fast CPU image readers

The RTX 3070, RX 7900 XTX and RTX 4090 serve their respective GPU groups. Each host uses four CPU threads and the same BF16 projector
to encode images in system RAM. The language model runs on the GPU.
Build the reader on each host with `STRATA_VISION_CUDA=OFF`,
`STRATA_VISION_HIP=OFF` and `STRATA_PORTABLE=OFF`. Omit the CUDA compiler
and architecture options. In the vision profile above, set `gpu` to `false`
and `exe` to the resulting CPU reader. Keep the reader resident and use
the same 300-token image limit. Verify image completions on every deployment
behind an alias before enabling it at the public gateway.

Run `tests/inference_api.py` against a disposable copy of the PostgreSQL schema
using `PYTHONPATH=scripts`, `TEST_INFERENCE_SERVICE`, and
`TEST_INFERENCE_ACCOUNTS`. Pass a funded and an unfunded test subject separated
by a comma.

## Saved QCodex project tips

After Qwen finishes a turn you want to keep, enter `/save-tip WebOS logs` in QCodex. Preparing the named conversation sends one billable request. When it replies `READY`, enter `/btw What failed in those logs?`. Reopen the named tip on the same app server to ask a different question from the same starting point. Each answer stays in its own side conversation. [QCodex terminal commands](https://github.com/CC-David-CC/codex/blob/14cfe2e38e8a0f9fcca67c5389c82adc23a6f383/qcodex/README.md)

QCodex adds a saved-turn marker to the conversation. The gateway derives the private worker cache key from the authenticated account, model, tools, template settings and messages through the saved turn. Fast and Xfast wait for the selected tier in arrival order. A client can cancel while waiting. Run `qcodex tip-queue --watch` in a second terminal to see that account's waiting and generating tips. The launcher reads `GET /v1/tip-queue`. Account admission limits still apply.

The worker can restore a compatible local checkpoint or replay the conversation supplied by QCodex. Both paths use the same side-question command. An already resident input token costs zero CC. The receipt distinguishes verified RAM restores, disk restores, evaluated input and accepted output. Each request rounds up once. A first question on the other processor can require a replay, and its next question can reuse that processor’s saved prefix.

In the December 10 rehearsal, QCodex 0.174.0 on surface13-8 opened a named tip
through the regular API hostname with a test-only route. Both Q4 GPUs reread
all 5,542 saved log tokens when their checkpoint was missing, expired,
incompatible or disabled. Reinstating the original checkpoint and restarting
the rehearsal worker restored 10,900 prefix tokens on llm-49 and 10,901 on
llm-60. That next question reread zero saved log tokens on either GPU. All 20
turns matched an independent worker execution and one fee-free posting in the
disposable wallet. The saved source and tip histories retained their hashes.

In a separate queue check on each physical GPU, one client was generating and
three clients were waiting. Cancelling the middle waiter cost zero CC. The
other two ran in arrival order. Each GPU's native inventory recorded three
executions, including the interrupted generation. Its wallet charged only the
work measured through cancellation and released the unused reservation.

## Per-turn cache and charge receipts

Use an authenticated GET to `/v1/goal-usage?scope=turn&thread=UUID&turn=UUID` for one conversation turn. The owner filter covers every model call within the turn, including tool follow-ups. The default scope retains the goal lookup. A turn without a goal can have a turn receipt. The duration spans first request admission through last settlement and can include tool waits. While pending, the counters cover only settled requests and the duration is null. Reused input is the sum of resident, host RAM and local disk counters. Total input also includes newly evaluated tokens. The output count is the number of accepted tokens.
