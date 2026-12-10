# Live Qwen4 worker speeds and prices

On December 10, 2026, `api.ksu.codes` began charging by measured token work on the selected worker. The nine host-and-processor groups share fourteen physical slots on five machines. The four speed aliases use those same slots. AI Chat and GPU Text retain their own app prices. [Public API and queue commands](public-inference/README.md)

![Measured fresh input and output throughput and CC per token for nine worker groups](public-inference/worker-rates.svg)

## What happens when you ask a side question

Enter `/save-tip WebOS logs` after a completed turn. Once the saved chat replies `READY`, ask `/btw What failed?`. Reopen that same tip to ask a second, independent question. To send it to the other processor on the same host, enter `/btw --cpu What failed?` or `/btw --gpu What failed?`. A second terminal can watch with `qcodex tip-queue --watch`. For a completed goal, `qcodex goal-usage --goal UUID --summary` shows how many tokens were reused, restored, read and generated, with the settled CC total. [Terminal and socket commands](https://github.com/CC-David-CC/codex/blob/944d400d37fc2a8cf04603fdcfd0c0a21c63f889/qcodex/README.md)

![Actual credit charges for warm, restored and replayed GPU questions and live CPU and GPU handoffs](public-inference/saved-tip-costs.svg)

| Side question | llm-49 | llm-60 | Environment |
|---|---:|---:|---|
| Same GPU, resident | 934 CC | 1,492 CC | Isolated GPU on public rehearsal route |
| Same GPU, restored from disk | 1,912 CC | 2,141 CC | Isolated GPU on public rehearsal route |
| Same GPU, checkpoint missing | 14,551 CC | 23,282 CC | Isolated GPU on public rehearsal route |
| GPU tip → first CPU question | 4,190 CC | 2,995 CC | Production, public Responses API |
| Same GPU tip → next CPU question | 17 CC | 14 CC | Production, public Responses API |
| CPU tip → first GPU question | 9,363 CC | 14,982 CC | Production, public Responses API |
| Same CPU tip → next GPU question | 1,096 CC | 1,750 CC | Production, public Responses API |

The first CPU question evaluated 11,964 input tokens on llm-49 and 11,965 on llm-60. Each CPU evaluated only 38 tokens on its next question. In the reverse direction both first GPU questions reread all 5,542 saved log tokens. Both next GPU questions reread zero. Each processor can reuse its own prefix after the initial handoff. Production uses a two-pass GPU profile and a one-pass CPU profile. Direct CPU/GPU checkpoint transfer passed separately on a matched one-pass llama.cpp pair on llm-60.

## End-to-end checks

| Check | llm-49 | llm-60 | Where it passed |
|---|---|---|---|
| Two independent `/btw` answers with the original conversation intact | Pass | Pass | surface13-8, ordinary live API |
| Same checkout, linked Git worktree and different project, then reopen the original tip | Pass | Pass | surface13-8, ordinary live API |
| Same-host `/btw --cpu` and `/btw --gpu`, then return to the original processor | Pass | Pass | surface16-1 disposable terminals, ordinary live API |
| Restart with disk checkpoint | 0 saved log tokens reread | 0 saved log tokens reread | surface13-8, isolated Q4 workers |
| Missing, expired, incompatible or disabled checkpoint | 5,542 saved log tokens reread | 5,542 saved log tokens reread | surface13-8, isolated Q4 workers |
| Cancel a queued request and admit the remaining waiters in FIFO order | 0 CC for the waiter | 0 CC for the waiter | Occupied isolated workers |

The live discovery and generation check covered all nine group names and all four speed aliases. Thirteen independently checked answers matched thirteen fee-free payments totaling 1,037 CC. On the two large GPUs, the separate live fork test matched 16 requests to 16 signed receipts. The CPU/GPU handoff test matched another 20. Each test wallet returned its unused funds to the treasury. A signed-in check on ksu.codes also verified the pricing notice in **Account Management → API keys**.

QCodex 0.174.0 ran on the three Surfaces. The gateway and Responses bridge revisions below identify the code that handled the live study. The public dataset contains phase timings and aggregate token counts. Request IDs, wallet records and conversation histories are retained in the private operator lab. [WebOS gateway](https://github.com/CC-David-CC/WebOS/commit/2193923587869f9772e3e7a7a01571418a9320c9) · [Responses bridge](https://github.com/CC-David-CC/litellm/commit/10d8a4862a131bf9c30815a122c948abbd21e8a2) · [Plotted measurements](public-inference/worker-study-20261210.json) · [Figure generator](public-inference/plot_worker_study.py) · [Ledger reconciliation](../tests/inference_metered_ledger_audit.psql)

## Electricity at $0.25/kWh

The first two speed columns come from one isolated, fresh, approximately 600-token prefill and 96 accepted tokens per physical slot. The model started a predictable counting sequence. The R730 figures pool measured tokens and phase time across individual workers. A long code review, speculative acceptance, prompt length and the workload mix can produce different speeds. Board limits come from nvidia-smi and the Radeon driver. The CPU wattage allowances use vendor TDP. The R730 CPU row allocates two 145 W packages equally over four occupied CPU slots. CPU boost, memory, cooling and the rest of the system affect wall consumption.

| Worker | Slots | W per slot | Fresh tok/s | Output tok/s | Estimated $/million fresh | Estimated $/million output |
|---|---:|---:|---:|---:|---:|---:|
| R730 CPU | 4 | 72.5 | 22.7 | 9.2 | 0.2222 | 0.5484 |
| llm-49 CPU | 1 | 65 | 26.8 | 13.4 | 0.1686 | 0.3380 |
| llm-60 CPU | 1 | 170 | 95.3 | 23.5 | 0.1238 | 0.5028 |
| llm-79 CPU | 1 | 65 | 14.5 | 8.5 | 0.3123 | 0.5316 |
| R730 P4 | 3 | 75 | 190.7 | 28.0 | 0.0273 | 0.1861 |
| monitor-middle RTX 3070 | 1 | 240 | 590.1 | 75.3 | 0.0282 | 0.2214 |
| llm-79 RX 7900 XTX | 1 | 285 | 421.1 | 122.9 | 0.0470 | 0.1611 |
| llm-49 RTX 4090 | 1 | 450 | 1,440.9 | 294.9 | 0.0217 | 0.1060 |
| llm-60 RTX PRO 6000 | 1 | 540 | 2,430.0 | 468.8 | 0.0154 | 0.0800 |

For a phase, multiply device watts by one million tokens, divide by measured tokens per second and by 3,600,000 joules per kWh, then multiply by $0.25. At the configured board limits the 4090 costs $0.1125 per hour and the RTX PRO 6000 costs $0.135 per hour. Both finished the short test before their board sensors could provide a stable average. Sources for the CPU assumptions are the [R730 Xeon](https://www.intel.com/content/www/us/en/products/sku/81059/intel-xeon-processor-e52697-v3-35m-cache-2-60-ghz/specifications.html), [7600X3D](https://www.amd.com/en/products/processors/desktops/ryzen/7000-series/amd-ryzen-5-7600x3d.html), [7950X](https://www.amd.com/en/products/processors/desktops/ryzen/7000-series/amd-ryzen-9-7950x.html) and [2700](https://www.amd.com/en/support/downloads/drivers.html/processors/ryzen/ryzen-2000-series/amd-ryzen-7-2700.html).

The R730 completed seven independent requests in 43.00 s together versus 165.98 s in sequence. Its chassis sensor reported 6.7315 Wh ($0.001683) together and 18.7582 Wh ($0.004690) in sequence, including idle power over each request window. Three P4 requests together took 6.62 s. The four CPU requests together took 42.65 s. Each request got its own worker and history. These figures qualify parallel dispatch for this workload. A large shared-codebase analysis, cache compatibility among P4 workers and aggregate throughput under continuous load require separate measurements.

## Live CC per token

The following prices include the premium. The premium column breaks out the amount included for fresh input and for accepted output respectively. A premium buys access to the selected GPU group. Queued requests retain FIFO order.

| Model | Fresh or replayed input | RAM restore | Disk restore | Accepted output | Included GPU premium, input / output | 1,000 fresh + 100 output |
|---|---:|---:|---:|---:|---:|---:|
| `qwen4-r730-cpu` | 0.4 | 0.04 | — | 1.1 | 0 / 0 | 510 CC |
| `qwen4-llm-49-cpu` | 0.35 | 0.035 | — | 0.7 | 0 / 0 | 420 CC |
| `qwen4-llm-60-cpu` | 0.25 | 0.025 | — | 1 | 0 / 0 | 350 CC |
| `qwen4-llm-79-cpu` | 0.4 | 0.04 | — | 1.05 | 0 / 0 | 505 CC |
| `qwen4-r730-gpu` | 0.55 | 0.055 | — | 3.7 | 0 / 0 | 920 CC |
| `qwen4-monitor-middle-gpu` | 0.6 | 0.055 | 0.11 | 4.6 | 0.05 / 0.15 | 1,060 CC |
| `qwen4-llm-79-gpu` | 1.05 | 0.095 | 0.19 | 4.7 | 0.1 / 1.5 | 1,520 CC |
| `qwen4-llm-49-gpu` | 1.25 | 0.045 | 0.09 | 5.5 | 0.8 / 3.4 | 1,800 CC |
| `qwen4-llm-60-gpu` | 2 | 0.03 | 0.06 | 8 | 1.7 / 6.4 | 2,800 CC |

A dash marks a worker without a production disk-restore path. Resident input costs 0 CC on every group. The machine-readable tariff also defines the restore rates used if additional sources are enabled.

The tariff uses $0.05 of modeled electricity per million CC as a calculation scale. CC has no assumed redemption or sale price. We multiply the electricity estimate by 0.10 for CPU work, round the resulting base price to the nearest 0.05 CC, and cap fresh CPU input at 0.40 CC. The CPU subsidy and GPU premiums are policy choices. Hardware purchase cost, utilization and queue demand have not been measured into this tariff.

Already resident tokens are free. A verified copy from host RAM costs 10% of the group's base fresh price and a verified local disk restore costs 20%. Freshly evaluated or replayed tokens and accepted outputs incur the posted rates. Charge speculation only for accepted output and charge input exactly once. Use integer thousandths of a CC throughout and round up once per request. Aggregate verified settled requests by unique request ID for each goal.

Before admitting work, cover the maximum permitted input and output under a versioned quote. Release the unused balance at the end. For multi-worker speed shortcuts, the ceiling must cover every eligible group and the receipt must identify the actual group. For a cancellation before work the charge is zero. After work starts, charge the verified partial counts. A signed worker retirement without a final receipt closes at zero CC and releases the hold. If a final receipt was saved, its outbox can deliver it later. The [machine-readable tariff](../scripts/webos_inference/group-prices-20261210.json) contains the base and premium components in thousandths of a CC.

## December 10 billing rehearsals before public rollout

Two production-profile PCC workers answered the same arithmetic question through the Responses bridge, WebOS gateway and a private LiteLLM router on box-webhost. Each used a disposable PostgreSQL wallet and the tariff above. The worker tokenized the text, obtained its spending authorization, ran inference, and signed its counts. The independent test calculated the charge from those counts and checked the posted ledger entry.

| Check | `qwen4-llm-49-gpu` | `qwen4-llm-60-gpu` |
|---|---:|---:|
| Correct reply, 38 evaluated input tokens and 3 accepted output tokens | 64 CC from a 136 CC hold | 100 CC from a 204 CC hold |
| Retry with the same request ID | 1 posted charge in total | 1 posted charge in total |
| Disconnect during a different, longer reply | 45 evaluated + 40 accepted, 277 CC | 45 evaluated + 44 accepted, 442 CC |
| Cancel while waiting for the tier | 0 CC | 0 CC |
| Unfunded request | HTTP 402 before generation | HTTP 402 before generation |

Every case ended with zero open holds and zero transfer fees. Both live GPU services passed their health checks after the rehearsal. The isolated databases were dropped. These results apply to the two named GPUs. The original flat tariff was active when these isolated tests ran.

On surface13-8, a separate placement rehearsal used real QCodex side conversations. GPU-to-CPU and CPU-to-GPU each passed on both hosts. All four children returned the parent's hidden code and all four parent-history hashes matched afterward. A separate cold CPU turn on llm-49 processed 15,259 fresh tokens and returned the correct code after 382.72 seconds. The compatible cross-processor checkpoint experiment used a matched pair of llama.cpp engines. The production-profile PCC GPU and llama.cpp CPU can answer using transcript replay. [QCodex worker selection](https://github.com/CC-David-CC/codex/tree/qcodex/worker-placement/qcodex) · [Checkpoint compatibility results](https://github.com/CC-David-CC/Private_Context_COW/tree/qwen4-35b-a3b-integration/docs/context-cow/results/host-local-q4-20261210)

A second rehearsal compared every native execution ID against the posted request IDs. With two API keys using one disposable wallet, the second client received HTTP 402 while the first client's funds were held. Once settlement released those funds, the same second-client budget was admitted. Nine executions on each GPU matched nine settled requests. A synthetic database case also verified that inconsistent completion counters create a durable diagnostic and preserve the hold. A matching signed receipt settles only once.

The isolated CPU workers on llm-49, llm-60 and llm-79 each recorded five executions. On each host all five matched the ledger, including cancellation during output. A separate llm-60 run used the 400,000-token server configuration and interrupted the native process during a short sixth request. Five requests settled. The sixth had a durable worker checkpoint, an open reservation and a review record. The last checkpoint recorded 13 resident, 22 freshly evaluated and 9 accepted output tokens. The gateway requires complete evidence before posting a final charge.

Each of the four R730 CPU slots also passed five requests with independent engine and ledger counts. A later staging run enabled the tariff for all nine named groups and the four speed shortcuts simultaneously in a disposable database. The legacy Xslow, Fast and Xfast spellings produced metered charges on the physical worker that served each request.

For a named group, the saved-tip queue admits as many side questions as the group has worker slots. The R730 CPU group has four places and its GPU group has three. If a speed maps to exactly one group, both names use the same queue. Waiting requests can be cancelled. A side question retains its requested placement while the selected worker is busy.

The goal receipt reports the verified tokens used and the CC actually posted. In the disposable PostgreSQL rehearsal, a provider failure and a service interruption each had final counts of 6 resident, 5 restored from RAM, 4 restored from disk, 9 evaluated and 2 accepted tokens. Each settled at 0 CC. Redelivery of the receipt counted the work once. The owning account retrieved both goals. A second account received HTTP 404 for each goal ID. To repeat the accounting cases, set `TEST_INFERENCE_SERVICE` and `TEST_INFERENCE_ACCOUNTS` for a disposable database with the candidate tariff active and run `PYTHONPATH=scripts python3 tests/inference_waived_goal.py`. [PostgreSQL regression](../tests/inference_waived_goal.py)

The read-only flat-rate audit checks completed public requests against wallet postings, then traces each posted GPU charge to its originating public inference or WebOS compute request. Both services use the same description for some LLM charges. The audit uses their request identifiers to distinguish them and reports counts for missing and duplicate links. It covers recorded requests and ledger entries. Measuring total work at the engines requires their independent execution records. [Flat-rate reconciliation query](../tests/inference_flat_ledger_audit.psql)

Four native QCodex `/btw` questions per GPU were also qualified through a rehearsal route at `api.ksu.codes`. After a worker restart, both GPUs restored 11,140 tokens from disk and reread zero tokens of the 5,542-token evidence packet. The question returned 286 on both. With 727 new input tokens and four accepted output tokens, the fee-free rehearsal charge was 1,934 CC on llm-49 and 2,155 CC on llm-60. With the checkpoint unavailable, both answered a different question correctly after rereading all 5,542 log tokens. The ordinary production tariff stayed at 1 CC per completed request during the test.

The authenticated `GET /v1/tip-queue` response gives the request ID and available QCodex thread and turn IDs for each of the caller's waiting or running saved-tip requests. Opening `qcodex tip-queue --watch` in a second terminal shows the selected processor while a side question waits. In the occupied-worker rehearsal, the waiting account saw its request and a second account saw an empty list. Cancelling before dispatch removed the entry and released the hold for 0 CC. [QCodex usage](https://github.com/CC-David-CC/codex/tree/qcodex/worker-placement/qcodex)

The isolated llm-60 CPU served one running side question with three others waiting on the same account. A fifth received HTTP 429 at the four-request account limit. Cancelling the middle waiter cost 0 CC. Cancelling the running question after 143 fresh input tokens and 19 accepted output tokens cost 55 CC. The first and last waiters then answered 16 and 63, in that order, for 9 CC each. The native journal and wallet independently identified the same three executions. The total was 73 synthetic CC, with zero open holds and zero transfer fees. [Concurrent queue and wallet regression](../tests/inference_fifo_wallet.py)

The same four-client check passed on the isolated llm-49 CPU. Its running cancellation used 139 fresh input tokens and two accepted outputs for 51 CC. The two completed answers cost 10 CC each. The goal receipt accounted for all four admitted requests and 71 CC. The fifth request and the cancelled middle waiter produced zero native generations. Both CPU rehearsals used 16,384-token worker contexts beside the ordinary services.

On both large GPUs a client retried the same waiting request while four requests were admitted. The Responses bridge returned HTTP 409 for work already in progress. After the original completed, the retry returned its original request ID and saved answer. Both runs kept the surviving waiters in arrival order. Each GPU recorded exactly three executions for three posted charges, even with the two extra submissions. Cancelling the middle waiter cost 0 CC. The running cancellations charged 1,222 and 2,458 synthetic CC on llm-49 and llm-60 respectively. [Concurrent retry, cancellation and wallet regression](../tests/inference_fifo_wallet.py)

### Two side questions on the other processor

In the nine-group QCodex rehearsal, opening a saved GPU chat and entering `/btw --cpu` sent the question to the CPU on the same host. Entering `/btw --gpu` from a CPU chat made the reverse selection. Each sibling reopened the original named tip. The gateway charged the worker that actually answered. These are test-wallet prices under the candidate tariff.

| llm-60 with a 5,542-token document | Saved document tokens reread | Charge |
|---|---:|---:|
| GPU chat, first CPU question | 5,542 | 2,995 CC |
| Same GPU chat, second CPU question | 0 | 14 CC |
| Same GPU chat, CPU question after the CPU worker restarted | 5,542 | 2,994 CC |
| CPU chat, first GPU question with the parent prefix pinned | 5,542 | 24,102 CC |
| Same CPU chat, second GPU question | 0 | 1,750 CC |
| Same CPU chat, GPU question after the GPU worker restarted without a local slot file | 5,542 | 24,090 CC |

Before the GPU fix, the second GPU question reported a resident tip and still reread the entire document for 14,972 CC. After the fix, the worker used 11,173 resident input tokens, evaluated 859 and accepted four output tokens. The wallet posted 1,750 CC once. The two-pass GPU and one-pass CPU build their own compatible state when first selected. The saved conversation survived each worker restart.

On llm-49 the first CPU question from a GPU chat reread the 5,542-token document for 4,198 test CC. The second reused 11,941 resident tokens and evaluated 38 fresh input tokens for 17 CC. Returning to the original GPU reread zero document tokens. Under memory pressure from the extra 16,384-token rehearsal CPU, the GPU declined its disk save to protect the host's free-memory floor. QCodex retained the named conversation and both processors answered from it.

In the reverse direction on llm-49 the first GPU question cost 15,086 test CC. The next question used 11,189 resident tokens, evaluated 859 new ones, accepted four output tokens and cost 1,096 CC. Ten requests across both directions matched ten native executions. The wallet and treasury independently accounted for 39,511 CC with no outstanding holds or transfer fees. A final five-turn llm-60 run on the same worker revision again charged 1,750 CC for the second GPU question and balanced 28,808 CC across the five turns. [Worker change and hardware measurements](https://github.com/CC-David-CC/Private_Context_COW/commit/6c00f08fadf5853970bd34464cea6f6e08043949)

On December 10 the same-GPU restart and fallback suite passed all 20 turns over a tagged rehearsal route and reconciled 199,852 synthetic CC. After the rehearsal route was removed, a registered test account completed eight ordinary public QCodex turns across the same two GPUs at 1 CC each. Account retirement returned the unused 9,992 CC, with no fee or net treasury movement. At 10:16 EST all 2,677 recorded public completions matched exactly one wallet-to-treasury charge. All 76 additional GPU postings matched WebOS compute requests. This audit preceded the token-pricing cutover. [Public ledger audit](../tests/inference_flat_ledger_audit.psql)

### When a reply arrives before its receipt

A real QCodex `/btw` on surface13-8 reached a 400,000-token llm-60 CPU worker through the tagged `api.ksu.codes` rehearsal route. We stopped the isolated receipt service during generation. QCodex received the correct answer. PostgreSQL retained one reservation and posted zero charges while it waited for evidence. The CPU journal recorded 11,860 evaluated input tokens and three accepted output tokens.

After the receipt service restarted, the gateway committed the signed receipt. The rehearsal withheld the first acknowledgement, so the worker delivered the same receipt a second time. Both deliveries had the same digest. The wallet posted 2,968 test CC once and released the reservation. A second side question from the original saved chat used 11,815 resident tokens, evaluated 38 new tokens and cost 14 CC. All four native generations, including the original chat and its save, matched four wallet-to-treasury payments totaling 5,768 CC. The fee and outstanding balance on reservations were both zero. A production read-only check found none of the four rehearsal request IDs in the live ledger. [Worker restart regression](https://github.com/CC-David-CC/Private_Context_COW/blob/1f2c8c902dd5d355e40601c313f1a925284d14db/tools/test_qwen4_meter_outbox.py)

In the subsequent llm-60 CPU rehearsal, the engine was terminated after its journal recorded 13 resident input tokens, 22 evaluated input tokens and 9 accepted output tokens. The slot confirmed the original process had ended with an incomplete journal. The wallet charged 0 CC and released the full 709 CC reservation. Two recovery scans left zero holds and zero postings for this request. The saved conversation remains available for retry. Across the six requests in this 400,000-context rehearsal, every execution matched a settled order.

### Two accounts using the same client identifiers

In a separate 400,000-token llm-60 CPU rehearsal, two clients independently submitted identical requests with the same retry and goal IDs. The funded account could retrieve its completed reply under its original request ID. It paid once. The unfunded account received HTTP 402, incurred zero CC and generated zero tokens. Its goal lookup returned HTTP 404 before submission. After it submitted the request, its own goal summary showed one declined request, zero tokens and zero CC. Across this run, all six native executions matched six settled requests totaling 529 test CC.

The flat-price API suite also exercised two accounts using the same retry ID against a disposable PostgreSQL wallet and a simulated provider. Thirteen recorded requests included six completions. Each completion cost 1 CC and there were no outstanding holds or transfer fees. A separate read-only production audit at 10:47 EST matched all 2,677 recorded public completions to one 1 CC payment each. [Two-account API regression](../tests/inference_api.py) · [Production ledger audit](../tests/inference_flat_ledger_audit.psql)

### Starting a fork after the GPU restarts

A disposable QCodex terminal on surface13-8 saved a chat containing 5,542 tokens of WebOS logs. It opened a fork after each restart of an isolated GPU worker. The previous gateway answered correctly on llm-60, reread every log token and charged 22,480 test CC for the question. The candidate bridge identifies the fork's parent, and the gateway binds the checkpoint to the caller, model, tools and exact saved prefix. [Responses bridge change](https://github.com/CC-David-CC/litellm/commit/10d8a4862a131bf9c30815a122c948abbd21e8a2)

| Where the new fork worked | llm-49 GPU, test CC | llm-60 GPU, test CC | Saved log tokens reread on each GPU |
|---|---:|---:|---:|
| Original checkout, using the terminal's `/fork` command | 1,079 | 783 | 0 |
| Linked Git worktree, using the persistent socket | 1,375 | 1,263 | 0 |
| Separate Git project, using the persistent socket | 1,356 | 1,235 | 0 |

The six children gave the answers in the frozen logs. The workers restored 11,178 prefix tokens on llm-49 and 11,179 on llm-60, including the instructions and the document. New questions and working-directory details contributed fresh input. The source and saved parent retained their original histories. All ten requests, including the two original chats and their saves, matched ten fee-free wallet payments totaling 43,470 test CC. The ordinary public service continued to charge 1 CC per completed reply.

A further 12 turns tested continuity and recovery. Each child remembered a random worksheet number supplied only in its first question. The follow-up used resident input and cost 80 test CC on llm-49 and 122 on llm-60. With the checkpoint withheld and the worker restarted, each new fork answered correctly and reread all 5,542 document tokens. Restoring the file and restarting again brought that count back to zero on both GPUs. The 12 native requests matched 12 fee-free payments of 76,952 test CC in total. Both ordinary GPU and CPU services passed their health checks afterward.

At 11:17 EST the production ledger had zero entries for all 30 request IDs from the fork rehearsals, including the baseline and an interrupted driver run. All 2,677 recorded public completions each had one matching 1 CC payment. The remaining 76 GPU ledger entries belonged to WebOS compute jobs. [Production ledger query](../tests/inference_flat_ledger_audit.psql)
