# WebOS inference API

Open Account Management and choose **API keys**. Create a named key and copy it
when it is displayed. Use it as an OpenAI bearer key with the base URL
`https://api.ksu.codes/v1`. Call `GET /models` to list aliases. Send text messages
to `POST /chat/completions`. Standard SSE streaming is available with
`"stream": true`. Pass `"stream_options": {"include_usage": true}` to receive
the backend's token counts in the stream.

A completed reply costs 1 CC with zero transfer fee. The request history shows
requested and served tiers, usage, transcripts, and request IDs. Each ID
corresponds to a `gpu:<id>` ledger reference. Request and reply text is saved automatically and stays in the
account until the owner deletes it or the account closes.

The four default aliases are ordered from xslow to xfast. Configure ascending
aliases with `WEBOS_INFERENCE_MODELS`. On a capacity response, the API tries the
next tier in the same model family at the same price. If capacity runs out, it
returns 429 and releases the hold. Use `Idempotency-Key` to retry an ambiguous
request safely. Completed requests replay from retained history. A capacity
rejection allows a retry with the same key.

## Service configuration

Apply `schema.sql`, `002_retry_capacity.sql`, and `grants.psql` from
`scripts/webos_inference/` to the ledger database with the dedicated application role. Set `WEBOS_INFERENCE_PGSERVICE`
to its libpq service name. Set `WEBOS_INFERENCE_UPSTREAM` to the private
LiteLLM base URL including `/v1`. Load a separate router bearer credential as
`inference-router-key` using systemd credentials.

Deploy the backend with the inference module and publish the Account
Management app package. Configure Caddy with `site.caddy` using the existing
loopback WebOS listener. Keep one WebOS process serving this API so startup
recovery can distinguish abandoned requests. Restart recovery releases
unfinished holds and settles stored completed replies.

Run `tests/inference_api.py` against a disposable copy of the PostgreSQL schema
using `PYTHONPATH=scripts`, `TEST_INFERENCE_SERVICE`, and
`TEST_INFERENCE_ACCOUNTS`. Pass a funded and an unfunded test subject separated
by a comma.
