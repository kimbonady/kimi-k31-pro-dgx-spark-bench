# Reproduce the benchmark and inspect the results

## Public engineering reviews

The [case file](cases.json) holds one common system prompt and eight user documents. Send `instructions` as the system message and the selected case’s `document` as the user message, in that order. The first pass covers all eight IDs. The second pass repeats `delivery-alpha` and `ledger-alpha` with the same bodies and settings. The original run order follows the array in `cases.json`. Use a single request at a time for comparison with the reported latencies.

| Backend | Reasoning and output settings | Sampling |
|---|---|---|
| Local Kimi-fast v1.5.1 + Inferact | `reasoning_effort: "max"`, `max_completion_tokens: 163840` | `temperature: 1`, `top_p: 1` |
| Moonshot standard `kimi-k3.1-pro` | `reasoning_effort: "max"`, `max_completion_tokens: 163840` | Omit sampling parameters. The API fixes temperature at 1 and top-p at 0.95. |
| GLM Full K4-MC with DFlash2 | `thinking_token_budget: 131072`, `max_tokens: 163840` | `temperature: 1`, `top_p: 1` |

Use the OpenAI-compatible chat-completions route and `stream: false`. Use the GLM recipe’s native reasoning controls or verify that your proxy forwards them. The original local Kimi-fast build rejected an initial request with temperature 1 and top-p 0.95. The recorded local arms both used top-p 1. The hosted arm used Moonshot’s fixed sampling. [Kimi-fast v1.5.1](https://github.com/knapcio/kimi-fast/tree/v1.5.1) · [Moonshot API settings](https://platform.kimi.ai/docs/guide/kimi-k3-1-pro-quickstart#important-limits)

For example, build the hosted JSON body for the time-zone defect, using only the public case file.

```bash
jq --arg case rates-alpha '
  .instructions as $system
  | .cases[] | select(.id == $case)
  | {
      model: "kimi-k3.1-pro",
      messages: [
        {role: "system", content: $system},
        {role: "user", content: .document}
      ],
      stream: false,
      reasoning_effort: "max",
      max_completion_tokens: 163840
    }
' cases.json
```

Keep the final answer and its usage, wall time and finish reason. Score only the final answer using [the three binary criteria](rubric.md). Randomize labels within each case and record the judgment before revealing identities. If a response ends at its limit, preserve that response and mark any larger-budget replay separately. For repeats, compare verdict stability on the same input and retain both measurements.

## Local performance methodology

The [performance prompt file](performance-prompts.json) contains the exact generated messages and expected markers from the fixed-output and recall tests. The document-like records were generated from a seeded synthetic template. Send each case’s messages in order and use the case’s output allowance. For `c2` and `c4`, send that case’s two or four requests concurrently. For the main context series, repeat each prompt immediately. The native Kimi 128K case is the additional Kimi-only check.

- **Fixed-output batches.** The short prompt and the one-, two- and four-request series are distinct cases. Each response was expected to generate 384 tokens with thinking off. A marker oracle verified the output and `length` was the expected finish. Batch time is the interval from the first request start to the last completion. Divide total generation by that interval for aggregate throughput and by node count for throughput per Spark.
- **Context recall.** Use a distinct synthetic prompt for each nominal length, with three values to recover in order and a 192-token generation allowance. Send the exact same prompt again immediately. Record TTFT, the reported cache count and whether all three values were found in order. Nominal length is the target of prompt construction. The actual count is the tokenizer-specific number in the receipt.
- **Speedbench Quick.** Use Speedbench version 0.3.0 at `e95a638`, Quick mode, metrics enabled and the quality guard. The two measured runs used 30 prompts, two sentinels, a 160-token generation cap, temperature zero, low reasoning effort and concurrency one. Match the benchmark’s prompt-set identity when comparing. [Speedbench](https://github.com/knapcio/speedbench/commit/e95a638)
- **Drafter A/B.** Pin the target weights and runtime. Rebuild and verify the full rank pack set for each drafter so that its embedded weights are the ones being tested. Keep test messages and generation settings fixed. Record actual acceptance, emitted tokens per step, wall time and the oracle verdict. [Packed loader documentation](https://github.com/knapcio/kimi-fast/blob/v1.5.1/docs/running.md#choose-the-drafter)

## Data files

| File | Rows | Content |
|---|---:|---|
| [Cases](cases.json) | 8 | Synthetic inputs and common review instructions |
| [Rubric](rubric.md) | 8 | Mechanism, evidence and correction or check |
| [Request measurements](measurements.csv) | 30 | Scores, exact prompt fingerprint, output ceiling, usage, finish reason, latency and estimated hosted cost |
| [Final answers](synthetic-answers.jsonl) | 30 | Final answer text and its SHA-256, joined by pass, case and backend |
| [Throughput](throughput.csv) | 12 | Four matched batches across three local arms, with local verifier counters where reported |
| [Context and cache](context.csv) | 40 | Per-request input, cached and generated counts, TTFT and recall outcome |
| [Performance prompts and checks](performance-prompts.json) | 17 | Exact synthetic local throughput and recall messages, output limits and expected markers |
| [Speedbench request measurements](speedbench.csv) | 64 | Two sweeps with 30 measured cases and two sentinel rows each |
| [Speedbench quality guard](speedbench-guard.csv) | 60 | The separate 30 guard checks for each drafter |
| [Speedbench category summaries](speedbench-summary.csv) | 14 | Overall and category medians, geometric means and speculative counters |
| [Private review aggregates](review-aggregates.csv) | 18 | Anonymized totals for long and paired reviews, including the output-budget variants |
| [Agent replay aggregates](agent-replays.csv) | 4 | Two initial runs and two replays with the larger request allowance |

In the data, `glm` is GLM Full TP4, `kimi` is local Kimi TP6 with Inferact, `firecrab` is the same local setup with the adapted drafter, and `moonshot` is the hosted standard Kimi API. Blank fields denote unavailable or inapplicable measurements. Reasoning estimates come from retokenizing the separate local Kimi reasoning field. They are labeled separately from provider-reported counts. Estimated hosted cost uses public input and output pricing and reported cache usage. [Moonshot billing](https://platform.kimi.ai/docs/pricing/chat)

The private engineering measurements and figures can be inspected with the published aggregates. The three-way review inputs and final outputs are the independent synthetic corpus. The fixed-output and context results provide exact inputs and metric exports. Speedbench provides its own public prompt set through the pinned tool revision.

## Rebuild the figures

Run `python plot.py` from this folder with Matplotlib installed. The script reads only the included CSV files and writes the six images in `figures/`.
