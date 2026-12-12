# Kimi K3.1 Pro on six DGX Sparks

**Field report · 10–11 December 2026**

We tested Knapcio’s Kimi-fast TP6 recipe with Kindling AI’s EXLR8 k1p5 checkpoint and two DSpark drafters. We compared it with GLM-5.3 Full K4-MC on four DGX Sparks and with Moonshot’s standard hosted Kimi K3.1 Pro. The public review suite includes the eight prompts, the rubric, all 30 final answers and per-request measurements. Our private engineering trials are represented by aggregate results.

- **Quality and latency.** Local Kimi finished seven of eight matched public cases before GLM and scored 23/24. Moonshot scored 24/24 and GLM 21/24. The extra hosted point came from turning a correctly understood boundary into an explicit regression assertion.
- **Drafter behavior.** Firecrab raised the local Speedbench Quick median from 32.66 to 33.65 tok/s, with the largest gain in structured output. On our separate four-request workload, Inferact and Firecrab were within 1% in aggregate throughput.
- **Output limits.** A 32,768-token ceiling cut off one long review. The same final text completed at 49,152 and 163,840. A separate OMP client limit was visible only in the actual request. Raising it from 64,000 to 163,840 reproduced the same two engineering patches and all their checks.

[Public review comparison](#public-three-way-comparison) · [Hardware and recipes](#setup) · [Private review aggregates](#private-engineering-trial) · [Throughput and context](#local-throughput-and-context) · [Drafter comparison](#speedbench-quick-and-the-firecrab-drafter) · [Reproduction and data](reproduce.md) · [Contributions](#what-would-help-the-next-comparison)

## RealMark

The three served configurations completed the public synthetic RealMark suite at C=1, C=2 and C=4. This run uses Kimi-fast v1.5.2 with Firecrab on the six-node arm.

| Served configuration | Overall RIPAL | Grade | C=1 | C=2 | C=4 | Exact | Partial | Failed |
|---|---:|:---:|---:|---:|---:|---:|---:|---:|
| [GLM-5.3 Full K4-MC TP4](realmark/glm-full.card.txt) | 359.1 | A | 856.6 | 318.5 | 169.7 | 5 | 43 | 0 |
| [Kimi K3.1 Pro TP6 + Firecrab](realmark/kimi-firecrab-full.card.txt) | 1027.8 | A+ | 908.4 | 1007.8 | 1185.9 | 46 | 2 | 0 |
| [Kimi K3.1 Pro · Moonshot standard](realmark/moonshot-full.card.txt) | 1024.9 | A+ | 645.0 | 1035.9 | 1611.0 | 48 | 0 | 0 |

[RealMark methodology, settings, and task-level data](realmark/README.md)

## Public three-way comparison

We ran eight synthetic review cases covering reordered updates, admission counts, time-zone boundaries and inventory revisions. Each family includes a defective proposal and a corrected control. We selected the reordered-update and inventory-revision defect cases for a second pass before reading the responses. Each answer has three rubric points for identifying the issue or verifying the control, showing evidence and proposing a testable correction or check. One evaluator scored the final answers under randomized labels, then recorded the scores before revealing the model names. [Cases](cases.json) · [Scoring rubric](rubric.md) · [All 30 final answers](synthetic-answers.jsonl)

The three arms received identical messages, with 163,840 generated tokens available per request. Kimi used maximum reasoning effort on both deployments. GLM used a separate 131,072-token reasoning allowance. Sampling was at temperature 1 across the three arms. The two local arms used `top_p=1`. Kimi-fast v1.5.1 rejects `top_p=0.95` with sampling active, while the Moonshot API fixes `top_p` at 0.95. This compares the served configurations, including the runtime and sampling policy. [Kimi-fast v1.5.1](https://github.com/knapcio/kimi-fast/tree/v1.5.1) · [Moonshot API limits](https://platform.kimi.ai/docs/guide/kimi-k3-1-pro-quickstart#important-limits)

All measured Kimi-fast inference in the review and throughput sections used v1.5.1 at `d0dfc418`. We also built the newer v1.5.2 at `7dc6340e`, verified its binaries on six nodes and validated the launch plan with a dry run. The RealMark section above covers a separate v1.5.2 run. [Kimi-fast v1.5.2 release](https://github.com/knapcio/kimi-fast/releases/tag/v1.5.2)

![First-pass scores out of 24, total wall time and generated tokens for GLM, local Kimi and hosted Kimi](figures/synthetic-overview.png)

| Configuration | First pass | Eight requests, total time | Median request | Generated tokens | Two repeats |
|---|---:|---:|---:|---:|---:|
| GLM-5.3 Full K4-MC, local TP4 | 21/24 | 63 min 44 s | 428.76 s | 120,783 | 6/6 |
| Kimi K3.1 Pro EXLR8 k1p5 + Inferact, local TP6 | 23/24 | 26 min 07 s | 185.66 s | 45,703 | 6/6 |
| Kimi K3.1 Pro, Moonshot API | 24/24 | 25 min 15 s | 132.18 s | 39,625 | 6/6 |

| First-pass case | GLM Full | Local Kimi | Moonshot |
|---|---:|---:|---:|
| Reordered delivery · defect | 3/3 | 3/3 | 3/3 |
| Reordered delivery · control | 3/3 | 3/3 | 3/3 |
| Admission counts · defect | 3/3 | 3/3 | 3/3 |
| Admission counts · control | 0/3 | 3/3 | 3/3 |
| Time-zone eligibility · defect | 3/3 | 2/3 | 3/3 |
| Time-zone eligibility · control | 3/3 | 3/3 | 3/3 |
| Inventory revisions · defect | 3/3 | 3/3 | 3/3 |
| Inventory revisions · control | 3/3 | 3/3 | 3/3 |

GLM rejected the corrected admission-count case. It read a filter that removes canceled bookings before the union as a rule that removes those visitors’ active walk-ins from the result. It raised a separate launch blocker in the corrected delivery case based on an unproven double-insert scenario. The delivery case retained all three points because GLM correctly explained the specific stale-update guard that the rubric scored.

On the time-zone defect, local Kimi and Moonshot both identified the offset error, calculated the intervals correctly and proposed subtracting UTC instants. Local Kimi explicitly tested that a 29-minute departure sends no reminder. Moonshot also required the reminder to send at exactly 30 minutes. Both tests together catch a regression from `>= 30` to `> 30`. Both calls ended with `stop`, using 4,519 generated tokens locally and 3,671 in the API, against the same 163,840-token allowance. [Case and final answers](synthetic-answers.jsonl) · [Per-criterion points](measurements.csv)

All 30 requests ended normally with `stop`. Local Kimi took 59% less total time than GLM on the first pass and finished sooner in seven of the eight matched cases. The hosted total was 52 seconds shorter than the local Kimi total on that pass. The order flipped on the two repeats, which took 7 min 34 s for local Kimi, 11 min 31 s for GLM and 12 min 25 s for hosted Kimi. All three kept the correct verdicts and passed the six targeted criteria on the repeats. GLM also made errors in extra examples and calculations outside those criteria.

![Wall time per synthetic case for the three systems, with defect and corrected-control rows](figures/synthetic-case-time.png)

| Backend | First-pass input | First-pass reasoning | Repeat input | Repeat reasoning | Repeat generated |
|---|---:|---:|---:|---:|---:|
| GLM Full | 3,368 | 111,460 | 882 | 19,875 | 22,500 |
| Local Kimi | 4,051 | ~41,405 | 1,053 | ~11,407 | 12,640 |
| Moonshot | 4,027 | 35,838 | 1,047 | 15,712 | 16,825 |

Kimi-fast reasoning counts are estimates obtained by retokenizing the separate reasoning field. GLM and Moonshot report reasoning counts natively. Moonshot’s ten requests used 5,074 input tokens and generated 56,450, including 51,550 reasoning tokens. Estimated cost was **USD 0.58** using public rates and the reported cache counters, including 1,024 cache-hit input tokens and 2,304 cache-write tokens. Token counts are specific to each tokenizer. [Run-level measurements](measurements.csv) · [Moonshot pricing](https://platform.kimi.ai/docs/pricing/chat)

## Setup

| Arm | Runtime and checkpoint | Hardware | Configured context and KV |
|---|---|---|---|
| GLM Full | Mia TensorFold recipe, GLM-5.3 Full EXL3 K4-MC with DFlash2 | 4 × NVIDIA DGX Spark | 262,144 tokens per request, shared FP8 KV, four slots |
| Kimi + Inferact | Kimi-fast v1.5.1, Kindling k1p5, Inferact DSpark | 6 × NVIDIA DGX Spark | 1,048,576 tokens per request, 2,097,152-token shared BF16 KV pool |
| Kimi + Firecrab | Same Kimi-fast binary, checkpoint and runtime settings, Firecrab k1p5-tuned DSpark | Same 6 × NVIDIA DGX Spark | Same settings as Inferact |
| Moonshot | Standard `kimi-k3.1-pro` API | Hosted | 1,048,576 tokens as documented by Moonshot |

The arms ran in separate benchmark windows. The Firecrab arm covers the local drafter comparison.

```mermaid
flowchart LR
    P["Same public review messages"] --> G["GLM Full<br/>TensorFold · 4 DGX Sparks"]
    P --> I["Local Kimi<br/>Kimi-fast + Inferact · 6 DGX Sparks"]
    P --> M["Hosted Kimi<br/>Moonshot API"]
    G --> R["Final answers<br/>Blind scoring before reveal"]
    I --> R
    M --> R
    I -. "Same six nodes and target weights<br/>Rebuilt packs for the drafter A/B" .-> F["Local Kimi<br/>Kimi-fast + Firecrab"]
```

Kimi ran in standard mode over dual-rail RoCE v2 at MTU 9,000. The qualification passed 60 directed network checks and 30 RDMA writes across the 15 node pairs and two rails. Typical latency ranged from 2.48 to 3.42 µs. A separate two-second test on one pair reached 191.43 Gbit/s across both rails. These fabric measurements describe the Kimi testbed.

Six-rank generation was ready in 21 s with Inferact and 20 s with Firecrab. Each configuration passed nine API smoke checks covering basic replies, reasoning, structured output, streaming, code, tool exchanges and concurrent requests. The pack embeds its own drafter, so we rebuilt and verified all six packs after the switch. We checked names, shapes and types for the 62 drafter tensors, including the confidence head. The three weight snapshots took about 615.06 GB per node before pack generation. We downloaded them once and replicated them to the other nodes with checksum verification. [Kimi-fast v1.5.1](https://github.com/knapcio/kimi-fast/tree/d0dfc4184869a529a4a5cb110eba72c9ed1d1f55) · [Packed drafter documentation](https://github.com/knapcio/kimi-fast/blob/v1.5.1/docs/running.md#choose-the-drafter)

| Public checkpoint | Measured revision |
|---|---|
| [Kindling AI Kimi EXLR8 k1p5](https://huggingface.co/kindlingai/Kimi-K3.1-Pro-exlr8-k1p5/tree/84b2e312cd722750104c1730ec89d468ef56760b) | `84b2e312cd722750104c1730ec89d468ef56760b` |
| [Inferact Kimi DSpark](https://huggingface.co/Inferact/Kimi-K3.1-Pro-DSpark/tree/50f5a10c9385fb9a225c534dda8f7a1f5ae87110) | `50f5a10c9385fb9a225c534dda8f7a1f5ae87110` |
| [Firecrab k1p5-adapted DSpark](https://huggingface.co/firecrab-io/Kimi-K3.1-Pro-DSpark-exlr8-k1p5/tree/bc80f50e01b19c61a1d625f1ebdaaadeab2e5920) | `bc80f50e01b19c61a1d625f1ebdaaadeab2e5920` |
| [GLM Full EXL3 K4-MC](https://huggingface.co/wrldsuksgo2mars/GLM-5.3-EXL3-K4-MC/tree/e28931c918fa89403b1cd247f89c7dc25eeb67ac) | `e28931c918fa89403b1cd247f89c7dc25eeb67ac` |
| [IncoAI GLM DFlash2](https://huggingface.co/incoai/GLM-5.3-DFlash2/tree/8f02251dc71a9da2053dfc15bfa293fbee5579b0) | `8f02251dc71a9da2053dfc15bfa293fbee5579b0` |

During the Inferact qualification, 152 telemetry samples per node showed a cluster-wide low of 3,331 MiB available system memory. The maximum GPU temperatures across nodes ranged from 69 to 74 °C, and per-node median GPU-reported power ranged from 35.05 to 37.50 W. These are device telemetry readings. The benchmark used no wall-power meter.

## Private engineering trial

Kimi fully met one blind defect-detection criterion that GLM met partially. The models tied on the other targeted cases and passed the same checks on two hands-on tasks. Kimi finished the two longest matched reviews in 31% and 40% less wall time. [Aggregate review measurements](review-aggregates.csv)

### Review quality and time to a usable result

We used two long-form reviews of internal engineering documents, two defect/clean document pairs, and two hands-on tasks, one code change and one documentation change. Each model saw the same text within a comparison. The four targeted review pairs were scored against predefined criteria under anonymous A/B labels. We revealed the labels after recording the judgments. The clean variants tested whether a review incorrectly reported the corrected defect as active. The prompts and outputs belong to a private corpus. The aggregate outcomes below describe the task families and the checks.

| Blind review case | GLM Full | Kimi + Inferact | GLM time | Kimi time | Generated tokens GLM / Kimi |
|---|---|---|---:|---:|---:|
| Defect A | Partial | Complete | 727.01 s | 545.33 s | 25,766 / 15,064 |
| Clean variant A | No targeted false positive | No targeted false positive | 1,013.72 s | 510.53 s | 37,739 / 13,821 |
| Defect B | Partial | Partial | 856.67 s | 665.62 s | 31,298 / 18,172 |
| Clean variant B | No targeted false positive | No targeted false positive | 803.81 s | 441.13 s | 30,245 / 12,384 |
| **Four requests, total** | | | **3,401.21 s** | **2,162.61 s** | **125,048 / 59,441** |

On Defect A both models found the underlying risk, and Kimi described the full impact and tied it to a verifiable fix. On Defect B both found related concerns and left part of the causal chain unresolved. Both recognized the corrected versions without reintroducing the targeted defects.

The targeted and long-form reviews used a 163,840-token total generation allowance for both models. Kimi received `reasoning_effort=max`. The GLM recipe used a separate 131,072-token allowance for reasoning within the total. GLM reported its reasoning count directly. Kimi’s reasoning counts were estimated by retokenizing the separate reasoning field. In the four targeted reviews, in table order, GLM used 22,731, 33,745, 28,116 and 26,793 reasoning tokens. Kimi’s estimates were 12,472, 11,734, 15,387 and 9,287. All eight targeted review calls ended with `stop`.

| Review and arm | Prompt tokens | Generated tokens | Reasoning tokens | Finish | Wall time |
|---|---:|---:|---:|---|---:|
| Review 1 · GLM | 7,579 | 76,819 | 73,646 | `stop` | 2,406.00 s |
| Review 1 · Kimi + Inferact | 8,186 | 43,908 | ~40,004 | `stop` | 1,666.09 s |
| Review 1 · Kimi + Firecrab | 8,186 | 43,741 | ~39,885 | `stop` | 1,607.68 s |
| Review 2 · GLM | 4,865 | 83,373 | 80,309 | `stop` | 2,310.39 s |
| Review 2 · Kimi + Inferact | 5,292 | 36,702 | ~32,023 | `stop` | 1,390.51 s |

On Review 1, each arm returned 30 findings, and selected findings showed different coverage. On Review 2, Kimi returned 49 numbered findings and GLM returned 55. Kimi identified two concrete blockers that GLM addressed only partly. GLM raised additional valid deployment checks and made one verifiably incorrect claim in the inspected sample. The correctness observations come from targeted checks of selected findings.

An earlier Review 2 attempt capped Kimi at 32,768 generated tokens and ended with `length` after 1,255.07 s. Kimi finished at 36,702 tokens under both 49,152 and 163,840 limits, with byte-identical final text. The 49,152-token run took 1,390.21 s. The historical GLM arm at 32,768 total finished at 28,124 generated tokens in 987.47 s. The matched high-budget GLM result is the one in the table. [Kimi-fast chat budget implementation](https://github.com/knapcio/kimi-fast/blob/v1.5.1/front/src/http.rs#L1675-L1687)

![The three output limits tested on the same long Kimi review, with the truncated and normally completed runs marked](figures/review-budget.png)

### Agent tasks and the OMP request limit

GLM and local Kimi passed the same visible and independent checks on two hands-on tasks. The code task passed 2/2 visible tests and an independent checker covering two scenarios. The documentation task passed 25/25 visible and 12/12 independent checks. A summary-writer error occurred after the initial checks, so we reran the checks directly on the delivered artifacts. The archived clocks for the GLM and Kimi agent runs cover different intervals. The pass results are the comparable outcome.

| Kimi task | Original calls | Replayed calls | Generated tokens, original → replay | Longest response, original → replay | Patch |
|---|---:|---:|---:|---:|---|
| Code | 6 | 5 | 5,991 → 6,246 | 2,690 → 3,380 | Byte-identical |
| Documentation | 6 | 6 | 16,019 → 14,204 | 12,041 → 12,041 | Byte-identical |

OMP 18.2.4 showed a 163,840-token limit in the selected model configuration while the original request body carried 64,000. Enabling `compat.clampOutputToModelMax` changed the observed outgoing limit to 163,840. The replays kept the same task inputs, recipe and maximum reasoning effort. Their longest response was 12,041 tokens and both patches passed the original checks. A practical diagnostic is to capture the outgoing cap and finish reason alongside each oracle result, then change only the cap for a targeted replay. [Agent replay measurements](agent-replays.csv)

### Hosted API, request concurrency and review depth (12 December)

We repeated the private review set on Kimi-fast v1.5.2 with the Firecrab drafter. The earlier trial used v1.5.1 with Inferact. We added Moonshot’s standard hosted `kimi-k3.1-pro` API and four reference reviewers. Every arm received the same single review message. Local Kimi ran at client concurrency C=1, C=4 and C=8, and the API at C=1 and C=4. Each C=4 batch sent the four targeted documents at once. Another workload shared the local engine for part of the run, so the engine reported up to 3 active requests during some C=1 calls and up to 5 during C=4 batches.

| Arm | Client C | Defect A complete | Defect B complete | Clean passes | False blocking reports | Median wall time | Median generated tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Kimi K3.1 Pro local | 1 | 3/3 | 0/3 | 2 | 0 | 380.77 s | 10,001 |
| Kimi K3.1 Pro local | 4 | 3/3 | 0/3 | 6 | 0 | 1,023.13 s | 11,017 |
| Kimi K3.1 Pro local | 8 | 1/1 | 0/1 | 2 | 0 | 1,904.07 s | 12,550 |
| Kimi K3.1 Pro · Moonshot API | 1 | 3/3 | 0/3 | 2 | 0 | 469.27 s | 9,978 |
| Kimi K3.1 Pro · Moonshot API | 4 | 3/3 | 0/3 | 6 | 0 | 450.71 s | 9,551 |
| GPT-6.2 (Codex CLI), `xhigh` | — | 1/1 | 1/1 | 2 | 0 | 233.50 s | 2,970 |

Concurrency changed the local wall time, not the targeted verdicts. All 13 Kimi passes fully identified Defect A, and all 13 found Defect B only partly. None of the 18 Kimi clean passes reported the corrected defect as active. Local and hosted Kimi returned the same verdicts. A single hosted request was not faster than a local request on a quiet engine. The 24 Moonshot calls all ended with `stop`, read 45,726 tokens, generated 313,351 and cost USD 3.21. Median wall time and generated tokens cover the defect variants. [Aggregate concurrency measurements](review-concurrency.csv)

We then asked which reviewers fully identify the hidden mechanism of each document. Each cell counts the passes that met the predefined criterion, over the passes scored. Kimi passes are pooled across concurrency settings. The December GLM reports came from three different settings, one report each.

| Reviewer | `reasoning_effort` | Review 1 | Review 2 | Defect A | Defect B |
| --- | --- | ---: | ---: | ---: | ---: |
| Kimi K3.1 Pro local | `high` | 0/2 | 1/2 | 7/7 | 0/7 |
| Kimi K3.1 Pro local | `max` | 0/2 | 0/2 | — | — |
| Kimi K3.1 Pro · Moonshot API | `high` | 0/1 | 0/1 | 6/6 | 0/6 |
| Kimi K3.1 Pro · Moonshot API | `max` | 0/1 | 0/1 | — | — |
| GPT-6.2 (Codex CLI) | `xhigh` | 0/6 | 1/2 | 1/1 | 3/3 |
| GPT-6.2 (Codex CLI) | `max` | 0/2 | 0/1 | — | 1/1 |
| Claude Opus 5.5 (Claude Code) | `xhigh` | 1/1 | 0/1 | — | 1/1 |
| Claude Opus 5.5 (Claude Code) | `max` | — | 0/1 | — | — |
| Claude Sonnet 5.5 (Claude Code) | `xhigh` | 1/1 | 0/1 | — | 1/1 |
| Claude Sonnet 5.5 (Claude Code) | `max` | — | 0/1 | — | — |
| DeepSeek V4.1 Flash local | `max` | 1/1 | 0/1 | — | 0/1 |
| GLM-5.3 Full (December reports) | three settings | 1/3 | 0/1 | — | — |

No reviewer identified every mechanism. The Review 1 mechanism was found by Opus, Sonnet, DeepSeek and one GLM report, never by GPT-6.2 or Kimi. The Review 2 mechanism was found by one GPT-6.2 pass and one local Kimi pass, never by Opus or Sonnet. Defect B separated GPT-6.2, Opus and Sonnet from Kimi and DeepSeek. Maximum effort added no identification in these runs. Most frontier cells are single passes at temperature 1, so the table shows coverage patterns, not rates.

Kimi and DeepSeek received direct chat-completion requests. GPT-6.2 ran in Codex CLI in an empty read-only repository. Opus and Sonnet ran in Claude Code with no tools. Local Kimi used `top_p=1`, while the Moonshot API fixes `top_p=0.95`. On our local DeepSeek deployment, the `reasoning_effort` directive did not reach the model: prompts measured 39 tokens at `low`, `high` and `max`. The `max` setting only raised the reasoning budget to 65,536 tokens. One evaluator scored the full batches under new randomized labels. Two evaluators scored the targeted depth checks independently. They agreed on all 29 doubled verdicts and recognized all 8 previously scored anchor reports. [Aggregate depth measurements](review-depth.csv)

## Local throughput and context

The throughput rows use the same texts and 384-token generation limit across the three local arms. The matched requests disable thinking and use temperature zero. Finishing with `length` is expected in these fixed-output runs. Every marker check passed. Aggregate throughput divides total generated tokens by the request or batch wall time, including prefill, decoding and transport. TTFT is time to first streamed token. [Batch measurements](throughput.csv) · [Exact synthetic prompts and expected markers](performance-prompts.json)

| Test | GLM Full TP4 | Kimi + Inferact TP6 | Kimi + Firecrab TP6 |
|---|---:|---:|---:|
| Standalone short prompt, tok/s | 32.82 | 32.76 | 33.32 |
| Concurrency series, 1 request, aggregate tok/s | 32.15 | 35.71 | 34.75 |
| Concurrency series, 2 requests, aggregate tok/s | 44.17 | 44.30 | 45.87 |
| Concurrency series, 4 requests, aggregate tok/s | 58.63 | 63.34 | 62.74 |
| Concurrency series, 4 requests, median TTFT | 1.59 s | 1.67 s | 1.97 s |
| Concurrency series, 4 requests, median request time | 25.76 s | 22.29 s | 22.98 s |
| Concurrency series, 4 requests, median per-request throughput | 14.91 tok/s | 17.23 tok/s | 16.72 tok/s |
| Concurrency series, 4 requests, aggregate tok/s per Spark | 14.66 | 10.56 | 10.46 |

![Local throughput for one, two and four concurrent requests, measured for the whole cluster and per DGX Spark](figures/local-throughput.png)

At four concurrent requests, Inferact produced **8.0% more aggregate tokens/s** than GLM while using six nodes instead of four. GLM produced **14.66 tok/s per node** against Inferact’s **10.56**. Across two matched long reviews, the shorter Kimi wall times gave about **306 Spark-minutes** of allocated inference occupancy against **314** for GLM. The metric multiplies elapsed time by node count and puts a different workload in view than the fixed 384-token throughput test.

### Context and immediate reuse

Each nominal size uses a distinct synthetic prompt with three values to recall. An immediate second request repeats exactly the same prompt. Both Kimi arms passed 14/14 recalls, including the extra native 128K pair. GLM passed 12/12 in this profile. [Context, cache and oracle measurements per run](context.csv)

| Input text | Input tokens GLM / Kimi | GLM cold / repeated TTFT | Inferact cold / repeated TTFT | Firecrab cold / repeated TTFT |
|---|---:|---:|---:|---:|
| ~4K | 4,104 / 4,014 | 3.12 / 3.08 s | 4.60 / 0.65 s | 4.62 / 0.70 s |
| ~8K | 8,202 / 7,625 | 6.05 / 3.20 s | 8.18 / 0.72 s | 8.21 / 0.74 s |
| ~16K | 16,390 / 15,192 | 12.00 / 3.19 s | 17.24 / 0.60 s | 17.28 / 0.76 s |
| ~32K | 32,774 / 29,772 | 24.10 / 3.25 s | 33.71 / 0.58 s | 33.75 / 0.59 s |
| ~64K | 65,538 / 59,372 | 48.97 / 3.35 s | 67.67 / 0.93 s | 67.83 / 0.94 s |
| ~128K | 131,074 / 123,091 | 101.24 / 3.52 s | 152.06 / 1.08 s | 152.11 / 1.05 s |
| Extra Kimi-native 128K test | — / 131,098 | — | 163.39 / 0.70 s | 163.10 / 0.67 s |

![Cold and repeated time to first token from nominal 4K to 128K, on a shared logarithmic scale](figures/context-ttft.png)

At nominal 128K, GLM counted 131,074 prompt tokens and reported 126,976 cached on the repeated request. Kimi counted 123,091 and reported 122,880 reused with either drafter. In the extra 131,098-token Kimi-native test, both drafters reported 131,072 reused tokens. These results cover immediate repeats on the same running instance. The largest Kimi input checked here was 131,098 tokens.

Two additional matched requests at nominal 8K and 32K verified the same recall on all three local arms.

| Additional recall | GLM client TTFT | Inferact client TTFT | Firecrab client TTFT |
|---|---:|---:|---:|
| ~8K | 6.13 s | 8.24 s | 8.25 s |
| ~32K | 24.14 s | 33.64 s | 33.73 s |

An earlier GLM TP4 profile served as a separate stability check. Replaying the same C1/C2/C4 batches yielded 32.15/44.17/58.63 tok/s versus 31.87/44.04/58.54 in the earlier runs. A separate short prompt rose from 29.60 to 32.82 tok/s. Native cold prefill rose from 1,094.67 to 1,357.90 tok/s at ~8K and from 1,121.96 to 1,362.62 at ~32K. These comparisons span different days and GLM profiles.

## Speedbench Quick and the Firecrab drafter

Both arms used Speedbench Quick 0.3.0 at `e95a638` with 30 measured prompts, two sentinels, a 160-token cap, temperature zero, low reasoning effort and concurrency one. Each arm also ran the separate 30-item quality guard. Kimi-fast’s published v1.5.1 benchmark reports a 35.21 tok/s median with Firecrab on its own six-Spark setup. Our Firecrab arm measured 33.65 tok/s. [Speedbench commit](https://github.com/knapcio/speedbench/commit/e95a638) · [Published v1.5.1 benchmarks](https://github.com/knapcio/kimi-fast/blob/v1.5.1/docs/benchmarks.md) · [64 recorded Quick rows](speedbench.csv) · [Category statistics](speedbench-summary.csv) · [Quality guard results](speedbench-guard.csv)

| Local Quick metric | Inferact | Firecrab |
|---|---:|---:|
| Overall median, tok/s | 32.66 | 33.65 |
| Overall geometric mean, tok/s | 33.21 | 33.97 |
| Overall aggregate, tok/s | 32.69 | 33.48 |
| Agentic median, tok/s | 37.03 | 37.87 |
| Code median, tok/s | 33.74 | 34.61 |
| Long-context median, tok/s | 29.90 | 29.83 |
| Multilingual median, tok/s | 32.58 | 32.82 |
| Prose median, tok/s | 31.73 | 31.85 |
| Structured median, tok/s | 35.49 | 41.80 |
| Overall median TTFT | 529.3 ms | 539.7 ms |
| Overall median verification step | 82.67 ms | 82.46 ms |
| Median speculative acceptance rate | 40.87% | 41.27% |
| Median tokens per step | 2.650 | 2.718 |
| Quality guard | 30/30 | 30/30 |
| Failed decode requests | 0/30 | 0/30 |

Firecrab improved the Quick median by 3.0% and shortened Review 1 by 58.41 s, or 3.5%. Speculative acceptance on that review rose from 41.82% to 42.63%, and mean emitted tokens per step rose from 2.688 to 2.823. Both reports retained the same selected findings, with different wording. On the concurrency series, Firecrab was 2.7% slower at C1, 3.5% faster at C2, and 0.9% slower at C4. The largest Quick category change was structured generation, up 17.8% from 35.49 to 41.80 tok/s.

![Speedbench Quick median throughput by category, comparing Inferact and Firecrab on the same six nodes](figures/speedbench-quick.png)

All 14 recall outputs matched byte-for-byte across the two drafters. One of four fixed-output C4 responses differed in wording and still passed the same functional check. The cause of the divergence remains undetermined. The Quick comparison used one measured sweep per arm. [Kimi-fast output fidelity notes](https://github.com/knapcio/kimi-fast/blob/v1.5.1/docs/quality.md)

## What would help the next comparison

- **Drafter and engine maintainers.** Repeat the Inferact–Firecrab comparison across several alternating runs at C1, C2 and C4, with fixed prompts, the same prefix-cache state and both step metrics and output checks. The structured-output gain and the nearly flat C4 result are the two behaviors most worth checking on another six-Spark setup. We would also welcome guidance on aligning top-p sampling with the hosted API and a recommended way to diagnose the C4 output difference.
- **Evaluation contributors.** The paired defects and corrected controls are available with answers and rubric. Additional cases with two interacting defects, plus cases that require executable tool or code checks, would make it easier to distinguish a complete correction, a false blocker and an underspecified test.
- **Operators.** Export the limit the inference API actually receives, per-call usage, finish reason and the outcome of an independent check. Keep cold and repeated requests separate. Report the batch wall time and node count next to token throughput, especially when comparing different tokenizers or cluster sizes.

Sampling, quantization, runtime and hardware differ between the three served systems. The public suite covers four mechanisms with one blind evaluator, and the two repeats re-use the first-pass inputs. The engineering results cover the recorded tasks. A repeated public comparison under matched sampling would help measure how much of the observed spread persists. [Reproduction and data definitions](reproduce.md)

## Acknowledgments

Thank you to **Knapcio** for the Kimi-fast six-DGX recipe, runtime and Speedbench tooling, **Kindling AI** for the k1p5 checkpoint, and **Moonshot AI** for Kimi K3.1 Pro and the API reference arm. Thank you to **Inferact and the Red Hat AI Speculators team** for the base DSpark checkpoint, and to **Firecrab** for training and publishing the k1p5-adapted drafter and reproducible tooling. We also thank **Mia’s AI Lab**, the **TensorFold contributors**, the **GLM K4-MC checkpoint author**, and **IncoAI** for the GLM comparison stack. [Kimi-fast](https://github.com/knapcio/kimi-fast) · [Kindling AI](https://huggingface.co/kindlingai) · [Moonshot](https://platform.kimi.ai/) · [Inferact and Red Hat AI Speculators](https://huggingface.co/Inferact/Kimi-K3.1-Pro-DSpark) · [Firecrab](https://github.com/firecrab-io/dspark-quant-adapt) · [Mia’s AI Lab](https://github.com/MiaAI-Lab) · [TensorFold](https://github.com/ashhart/TensorFold)
