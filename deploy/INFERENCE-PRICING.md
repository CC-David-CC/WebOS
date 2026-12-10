# Proposed Qwen4 worker prices, December 10, 2026

The public inference API currently posts 1 CC per completed request. This rate study is for the proposed public API tariff. AI Chat and GPU Text have their own product prices. The worker measurements cover five hosts, nine host/processor groups and fourteen independently routed slots.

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

## Proposed CC per token

The following prices include the premium. The premium column breaks out the amount included for fresh input and for accepted output respectively. A premium buys access to the selected GPU group. Queued requests retain FIFO order.

| Worker group | Fresh input | Accepted output | Included premium, input / output | 1,000 fresh + 100 output |
|---|---:|---:|---:|---:|
| R730 CPU | 0.40 | 1.10 | 0 / 0 | 510 CC |
| llm-49 CPU | 0.35 | 0.70 | 0 / 0 | 420 CC |
| llm-60 CPU | 0.25 | 1.00 | 0 / 0 | 350 CC |
| llm-79 CPU | 0.40 | 1.05 | 0 / 0 | 505 CC |
| R730 P4 | 0.55 | 3.70 | 0 / 0 | 920 CC |
| monitor-middle GPU | 0.60 | 4.60 | 0.05 / 0.15 | 1,060 CC |
| llm-79 GPU | 1.05 | 4.70 | 0.10 / 1.50 | 1,520 CC |
| llm-49 GPU | 1.25 | 5.50 | 0.80 / 3.40 | 1,800 CC |
| llm-60 GPU | 2.00 | 8.00 | 1.70 / 6.40 | 2,800 CC |

This proposal uses $0.05 of modeled electricity per million CC as a calculation scale. CC has no assumed redemption or sale price. We multiply the electricity estimate by 0.10 for CPU work, round the resulting base price to the nearest 0.05 CC, and cap fresh CPU input at 0.40 CC. The CPU subsidy and GPU premiums are policy choices. Hardware purchase cost, utilization and queue demand have not been measured into this tariff.

Already resident tokens are free. A verified copy from host RAM costs 10% of the group's base fresh price and a verified local disk restore costs 20%. Freshly evaluated or replayed tokens and accepted outputs incur the posted rates. Charge speculation only for accepted output and charge input exactly once. Use integer thousandths of a CC throughout and round up once per request. Aggregate verified settled requests by unique request ID for each goal.

Before admitting work, cover the maximum permitted input and output under a versioned quote. Release the unused balance at the end. For multi-worker speed shortcuts, the ceiling must cover every eligible group and the receipt must identify the actual group. For a cancellation before work the charge is zero. After work starts, charge the verified partial counts. Pending or missing evidence needs reconciliation. The [machine-readable tariff](../scripts/webos_inference/group-prices-20261210.json) contains the base and premium components in thousandths of a CC.
