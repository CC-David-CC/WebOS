# Local qualification report · 16 December 2026

**Status** — Local development candidate. Both browser paths passed isolated settlement and restart checks. Production fleet qualification is outside this run. There were no live debits, public pushes, production database writes or deployments.

## Source lineage

The assembly branch feature/openviking started at 4d882e08bcb9cedbf20f0d09f59e12423b02d096. Its chat pins matched the existing viewer release. The local submodule branches named webos/openviking carry these changes.

| Component | Baseline | Tested revision | Changes |
|---|---|---|---|
| apps/ai-chat | eb98e8a | 2a06bff | Composer, launcher, file drafts, source links, routing config and tests |
| apps/open-webui | 0d61e88 | 4de2131 | Session, attachment adapter, middleware, source controls, command confirmation and launcher |
| apps/files | 394ddf0 | c013082 | Ask AI Chat in the account Files view |
| platform/desktop | 64bcffa | 22a8e40 | Shared assistant settings, confirmed launches and direct commands |
| platform/openviking | New pin | 8abcec841d90996830c6970040595e7830837349 | Unmodified fork with pgvector |

The parent changes assembly/viewer/account-app.mjs, scripts/{ai_chat_sso,open_webui_sso,run_development,package_viewer_backend}.py, scripts/webos_compute, deploy/openviking, .gitmodules and tests. Use the command guide under tests/openviking_lab. Keep the source bundles with the parent commit until the local pins are available to another checkout.

## Recorded results

* Real OpenViking, FastEmbed and PostgreSQL 18.3 with pgvector 0.8.1 ran on monitor-left. The worker used trusted mode, a separate database and 384-dimensional flat vectors. Three six-block Markdown documents created 18 level-2 vectors in the isolation run. After retiring the browser lab index and repeating the integration checks, zero rows remained under the private resource roots. No AGFS text, raw credentials or real user histories are included here.
* In Chromium, two registered PostgreSQL accounts used actual WebOS Files homes. AI Chat read A's PEBBLE-742 and B's INDIGO-913. Open WebUI read A's independent MAPLE-624 upload. All were named brief.md. All three responses opened the expected line 9. The input trace recorded exactly one evidence block, only the matching test code and a maximum of three selected passages per turn. The local Qwen3 1.7B model reported 277 input and 44 output tokens for A and 273 input and 41 output for B. The WebUI stream evaluated 191 prompt tokens and generated 45 tokens in llama.cpp. These are local measurements.
* A created Finch, metric instructions, Scale 1:100 and /brief in AI Chat. A second session recovered them in Open WebUI. The separate-subject test returned empty settings for B. After restarting the gateway, WebUI and OpenViking, disabling Read rejected A's old AI citation. The WebUI citation still opened. Forgetting in WebUI removed the scale. An earlier outage rehearsal with simulated file reads verified the next AI prompt contained Finch and excluded the scale, with a visible direct-read notice. An empty thread with preferences and search disabled used zero searches and gave the correct arithmetic answer.
* Three independent cold writes with a running embedding provider took 718, 722 and 743 ms. Warm queries took 33, 33 and 34 ms, with one find and no writes each. First use after idle or restart varied from under a second to 42.17 seconds. When the embedding process stopped, search timed out. Starting it again restored service after the fork's retry interval. Health checks should monitor both listeners. OpenViking can log ModelError during directory summary refresh on delete because the VLM is deliberately disabled. The verified block deletions still completed.
* The integration test removed a version from the real worker, detected missing hits, ran the cleanup queue and reindexed from an authorized snapshot. Its labels and result matched. It also exercised late revocation, changed file identity, a bogus citation and empty scopes. The save tests reject stale grants, stale selection digests and unrequested tool calls, including instruction-like content in a document and a skill.
* The Files and graphing Calculator packages from the assembled viewer passed the context menu handoff, visible folder listing and calculation in both launchers. The fixture uses a simulated desktop launch and account listing. Weather used the live WebOS provider and showed the timestamp and a stale warning on a cached response. A scripted WebUI tool stream produced one confirmed calculation and exactly one evidence block before and after the tool response.
* The pinned WordCraft CLI built from ff5edad3. The save exercise submitted a draft, fulfilled a pending WebOS ticket, verified saved SHA-256 prefix 0a5b8209b39f, then reopened the stored DOCX with a new sign-in in the locally served WordCraft browser engine. The text was visible in the editor. This exercise entered at the WordCraft service rather than a live model tool call.
* 67 Python tests and 48 subtests passed in the combined WebOS suite, including inference, compaction, sign-in, storage, queue, ledger and real retrieval. 120 Node tests passed. Fork pgvector tests passed 248 with two separate-pool cases skipped. Open WebUI commands, accounts and streaming smoke checks passed. The clean bootstrap created and reopened the test homes. The browser toolbar test verified cancellation, launch, memory confirmation, forgetting and cross-client profile display.
* On disposable clones, inference_api.py passed retry, insufficient balance, failure/refund, streaming, isolation and recovery against a test worker. Both inference_meter.psql and inference_public_billing_policy.psql passed. Eight signed checkpoint recovery cases each settled at 62 synthetic CC, including concurrent and repeated deliveries. Example hashed request references are 9ef28ed04b37, 0a206054ad49 and c90f54c3669c. These are separate database tests. The first browser pass used simulated receipts. The second used the installed dispatcher and an isolated ledger.

## Measured browser settlement

The isolated gateway ran all 19 files pinned in inference.sha256, verified against the host including the four active overrides. The standalone service issued WebUI credentials bound to the signed subject. AI Chat used its private dispatch socket. WebUI used the internal HTTP route and its native receipt endpoint. A local worker bridge verified dispatch signatures, obtained authorization before inference and submitted signed llama.cpp usage to the actual meter. The model was Qwen3 1.7B on CPU. The catalog slot exercised the qwen4-llm-49-gpu pricing group of qwen-groups-20261210-v1 solely for synthetic ledger tests.

| Client | Subject | Input | Cached | Output | Posted CC | SHA-256 request prefix |
|---|---|---:|---:|---:|---:|---|
| AI Chat | A | 327 | 0 | 43 | 646 | e937f8903a7a |
| Open WebUI | A | 794 | 3 | 45 | 1237 | 60d9046aa366 |
| AI Chat | B | 273 | 1 | 41 | 566 | a748ddff0ab6 |

Each request included three of six blocks exactly once. Each input and answer contained only its authorized code. Only A had Finch. The forgotten scale was absent. Each browser receipt matched one posted charge with zero transfer fee. Unfunded requests returned 402 with zero charge. The completed dispatch replay 6c135949257a settled once at 178 CC. An earlier independent retry test posted 199 CC once. Its initial isolation assertion reused the unfunded thread identifier, so the test now uses distinct threads.

After restarting PostgreSQL, MongoDB, both chat services, the gateway, inference service, model, signed worker bridge, embeddings and OpenViking, Chromium reopened all three saved turns and clicked each citation. The request count remained 28 and balances remained 7740 and 9434. A subsequent attachment-free turn with both defaults disabled returned 23 without profile or evidence and settled at 156 CC (f9c58d165ade). Rechecking saved receipts, settings and sources preserved 29 requests and balances of 7584 and 9434. The inference bootstrap also passed on a second fresh PostgreSQL cluster.

## Limits

The local harness supplies the outer desktop session transport. It uses real test principals and Files homes. The signed bridge buffers streamed responses and reports local model counters. It does not exercise production GPU hardware, checkpoint transfer between physical hosts or the separate CPU continuation route. CPU continuations retain their existing behavior of skipping the WordCraft context adapter. No production fleet credentials are included. Keep the private runtime archive separate from client packages.

The viewer artifact is the development-only files-preview profile with both launchers. The WordCraft engine was checked separately. Existing user data, receipts and both native histories must be retained for any later deployment. See README.md for rollback and access-retention details.
