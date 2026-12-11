# RealMark on three served configurations

The three arms ran Kindling AI RealMark `ripal-v19` at [9ee7e1f](https://github.com/kindlingai/realmark/tree/9ee7e1f66f4d6e32550a19aeebde9e9f2450391f). The official synthetic corpus covered record lookup and word transformations, with 40,000 history words and two warmup tasks per lane. The measured schedule was 16 tasks at C=1, eight per lane at C=2 and four per lane at C=4. Each route ran 48 measured tasks and 14 warmups. The input fixture and opening history hashes were compared across the three receipts. The generated padding matched across routes.

| Served configuration | Overall RIPAL | Grade | C=1 | C=2 | C=4 | Exact | Partial | Failed |
|---|---:|:---:|---:|---:|---:|---:|---:|---:|
| [GLM-5.3 Full K4-MC TP4](glm-full.card.txt) | 359.1 | A | 856.6 | 318.5 | 169.7 | 5 | 43 | 0 |
| [Kimi K3.1 Pro TP6 + Firecrab](kimi-firecrab-full.card.txt) | 1027.8 | A+ | 908.4 | 1007.8 | 1185.9 | 46 | 2 | 0 |
| [Kimi K3.1 Pro · Moonshot standard](moonshot-full.card.txt) | 1024.9 | A+ | 645.0 | 1035.9 | 1611.0 | 48 | 0 | 0 |

RIPAL is the benchmark's load score. The grade uses character-level match credit, while the exact count requires a valid keyed submission with exact text. A partial task earned positive credit below 100%. A failed task earned zero credit. A high grade can therefore include partial tasks. The separate [public review cases](../README.md#public-three-way-comparison) assess engineering reasoning.

## Concurrency levels

| Route | C | Measured seconds | RIPAL | Grade | Exact | Partial | Failed | Match | Cache hits / input |
|---|---:|---:|---:|:---:|---:|---:|---:|---:|---:|
| GLM-5.3 Full K4-MC TP4 | 1 | 550.67 | 856.6 | A | 0 | 16 | 0 | 97.907% | 95.0% |
| GLM-5.3 Full K4-MC TP4 | 2 | 1604.57 | 318.5 | A | 2 | 14 | 0 | 98.187% | 66.4% |
| GLM-5.3 Full K4-MC TP4 | 4 | 3040.49 | 169.7 | A | 3 | 13 | 0 | 97.827% | 3.8% |
| Kimi K3.1 Pro TP6 + Firecrab | 1 | 513.43 | 908.4 | A+ | 15 | 1 | 0 | 99.996% | 99.5% |
| Kimi K3.1 Pro TP6 + Firecrab | 2 | 451.97 | 1007.8 | A+ | 16 | 0 | 0 | 100.000% | 99.1% |
| Kimi K3.1 Pro TP6 + Firecrab | 4 | 366.16 | 1185.9 | A+ | 15 | 1 | 0 | 99.975% | 99.5% |
| Kimi K3.1 Pro · Moonshot standard | 1 | 1005.50 | 645.0 | A+ | 16 | 0 | 0 | 100.000% | 98.9% |
| Kimi K3.1 Pro · Moonshot standard | 2 | 506.12 | 1035.9 | A+ | 16 | 0 | 0 | 100.000% | 99.0% |
| Kimi K3.1 Pro · Moonshot standard | 4 | 251.71 | 1611.0 | A+ | 16 | 0 | 0 | 100.000% | 99.0% |

Cache percentages use the tokens RealMark accounts for in each measured profile. [Metrics with timing and cache](metrics.json) · [Task outcomes](tasks.csv) · [Per-request telemetry](requests.csv)

## Serving and reproduction

| Route | Context per lane | Reasoning and output budget |
|---|---:|---|
| Native TensorFold GLM | 262,144 tokens | `chat_template_kwargs.enable_thinking=false`, 4,096 tokens |
| Native Kimi-fast TP6 | 1,048,576 tokens | `chat_template_kwargs.enable_thinking=false`, 4,096 tokens |
| Moonshot Chat Completions | 1,048,576 tokens | `reasoning_effort=low`, 8,192 tokens including reasoning |

Use the [GLM and checkpoint setup](../README.md#setup). Local Kimi used Kimi-fast [v1.5.2 at `7dc6340e`](https://github.com/knapcio/kimi-fast/tree/7dc6340e72f1b5113a8aaf25eba94152b9ccb7b0) with the [Kindling AI k1p5 checkpoint](https://huggingface.co/kindlingai/Kimi-K3.1-Pro-exlr8-k1p5/tree/84b2e312cd722750104c1730ec89d468ef56760b) and the [Firecrab k1p5 DSpark drafter](https://huggingface.co/firecrab-io/Kimi-K3.1-Pro-DSpark-exlr8-k1p5/tree/bc80f50e01b19c61a1d625f1ebdaaadeab2e5920). It ran in standard lossless mode, on six DGX Sparks with the two RoCE rails, a 2,097,152-token sharded BF16 KV pool, 4,096 maximum batch rows and speculative length 8. [Binary hashes](kimi-fast-binaries.sha256) · [Pack hashes by rank](firecrab-packs.sha256)

Run the pinned upstream script on Python 3. Use your selected native HTTP listener as `BASE`, its model ID as `MODEL`, and the parameters in the table for `CAP` and `EXTRA`. For hosted Kimi use `BASE=https://api.moonshot.ai/v1` and `MODEL=kimi-k3.1-pro`, supply `MOONSHOT_API_KEY` in the environment, and add `--api-key-env MOONSHOT_API_KEY --context-window 1048576`. The two native model IDs were `glm-5.3-full-k4-mia` and `Kimi-K3.1-Pro-exlr8-k1p5`.

```bash
git clone https://github.com/kindlingai/realmark.git
cd realmark
git checkout 9ee7e1f66f4d6e32550a19aeebde9e9f2450391f
python3 -I ripal.py --base-url "$BASE" --model "$MODEL" \
  --lanes 1 2 4 --task-schedule 1:16 2:8 4:4 --warmup-tasks 2 \
  --history-words 40000 --seed 42 --timeout 600 --stage-timeout 1800 \
  --max-tokens "$CAP" --extra-body "$EXTRA" --first-request-retries 0 \
  --ui plain --color never --output result.json --summary-output result-summary.json
python3 -I ripal.py --render result.json --color never --card-output result.card.txt
```

The initial request deadline is 600 s. RealMark derives later deadlines from four times the preceding level's maximum response time. The measured-stage cap is 1,800 s, with 5,400 s for the resumed GLM C=4 stage. To reproduce GLM in one pass, supply `--stage-timeout 5400` on the GLM command. All measured requests use streaming and automatic tool selection. Native routes used the server's default cache and sampling parameters. Moonshot retained its hosted sampling and reasoning behavior.

## Relation to Knapcio's published results

Knapcio's 948.2-point v1.5.2 result covers C=1. The published full comparison used Kimi-fast v1.4.0 with RealMark at `957f600` and ran a separate probe. Our full run uses the newer RealMark revision without an integrated probe. The client connected to the native API over a LAN tunnel. The six TP6 hosts reported kernel `7.0.0-1025-nvidia`, driver `580.178.04`, a 2,418 MHz graphics application clock and normal timesharing for `kimi-serve`. Knapcio's v1.4.0 notes record kernel `6.17.0-1032-nvidia`, driver `595.91.07`, a 2,200 MHz GPU clock cap and real-time priority 99. [Knapcio's RealMark notes](https://github.com/knapcio/kimi-fast/blob/v1.5.2/docs/realmark.md)

## Hosted usage

Moonshot reported usage for 230 API calls. The list-price estimate is **$6.27** from 19,559,438 input tokens, including 18,850,816 cache hits, and 108,678 output tokens, including 42,164 reported reasoning tokens. Some canceled filler requests can lack final usage. The spend ledger retained 3 requests without final counters, outside the reported-usage estimate. [Pricing and cache policy](https://platform.kimi.ai/docs/pricing/chat)

## Transport pilots

Each condition below exercised one measured synthetic task. The first Moonshot submission hit the effective 2,528-token limit after using 2,369 tokens for reasoning. Replaying the same shallow case with an 8,192-token budget returned the exact text. The 40,000-word history pilot also returned the exact text and reached 76,723 prompt tokens.

On native GLM, `thinking_token_budget=0` still allowed a submission to spend all 2,528 tokens on reasoning. The replay with `chat_template_kwargs.enable_thinking=false` produced a submission with 97.54% character match. The long-history GLM pilot reached 69,806 prompt tokens and submitted a transformation with 99.82% match.

The initial GLM C=4 warmup reported 0% cache hits near 300,000 aggregate context tokens. Its response cadence projected more than the original 1,800 s of measured-stage time. We preserved C=1 and C=2 and invoked RealMark's native resume for C=4, with a 5,400 s measured-stage cap. The request deadline, model settings and workload schedule were held at the original settings.

GLM's measured cache-hit share fell from 95.0% at C=1 to 66.4% at C=2 and 3.8% at C=4. Its C=4 stage took 50 min 41 s and the longest responses repeatedly prefilled over 70,000 uncached tokens. RealMark displays the GLM throughput scores with its `with_failures_or_unverified_mix` status. The measured task detail shows 43 partial transformations with positive credit and five exact submissions. The per-level word-mix and warmup status are included in [the metrics](metrics.json).

Local Kimi had one partial transformation at C=1 and one at C=4. RealMark assigns those two levels the same `with_failures_or_unverified_mix` status, with a matching word mix at both levels. The hosted route submitted all 48 exact transformations. Each route ran once. The 2.9-point difference between the two overall Kimi scores is an observed difference for these runs.

Across the 144 measured tool calls per route, GLM reported zero reasoning tokens and Moonshot reported 34,952. Local Kimi supplied neither a separate reasoning counter nor reasoning text in those calls. The request data keeps an absent counter blank.

The full runs retain automatic tool selection. API and protocol errors, end reasons, output caps, and timing are available in the request data. The task data records whether the synthetic oracle accepted the whole transformation.
