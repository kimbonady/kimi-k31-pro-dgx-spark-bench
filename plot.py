#!/usr/bin/env python3
"""Rebuild the report figures from the public CSV files with Matplotlib."""

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)
COLORS = {"glm": "#3955a3", "kimi": "#007d70", "firecrab": "#b96019", "moonshot": "#805094"}
LABELS = {"glm": "GLM Full TP4", "kimi": "Kimi TP6 · Inferact",
          "firecrab": "Kimi TP6 · Firecrab", "moonshot": "Kimi · Moonshot"}
BACKENDS = ("glm", "kimi", "moonshot")
LOCAL = ("glm", "kimi", "firecrab")

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": "#152a42",
    "axes.labelcolor": "#223b53", "axes.edgecolor": "#c7d1dc", "axes.spines.top": False,
    "axes.spines.right": False, "xtick.color": "#435a71", "ytick.color": "#435a71",
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 12,
    "grid.color": "#dfe6ed", "axes.axisbelow": True, "figure.facecolor": "white",
})


def read(name):
    with (ROOT / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=170, bbox_inches="tight", pad_inches=0.16,
                metadata={"Software": "Matplotlib"})
    plt.close(fig)


def grid(ax, direction="y"):
    ax.grid(axis=direction, linewidth=0.65)


def legend(fig, ax, ncol=3):
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.07),
               ncol=ncol, frameon=False, handlelength=2.1, columnspacing=1.5)


def synthetic_overview(rows):
    fig, axes = plt.subplots(1, 3, figsize=(10.4, 3), layout="constrained",
                             sharey=True, gridspec_kw={"wspace": 0.13})
    totals = [[r for r in rows if r["pass"] == "passage-1" and r["backend"] == b] for b in BACKENDS]
    measure = [
        ("Rubric points", "Points out of 24", [sum(int(r["score"]) for r in group) for group in totals], 28, "{:.0f}/24"),
        ("Wall time", "Sum across 8 requests (min)",
         [sum(float(r["elapsed_seconds"]) for r in group) / 60 for group in totals], 76, "{:.1f}"),
        ("Generated tokens", "Sum across 8 requests (thousands)",
         [sum(int(r["generated_tokens"]) for r in group) / 1_000 for group in totals], 148, "{:.1f}"),
    ]
    for ax, (title, units, values, xmax, fmt) in zip(axes, measure, strict=True):
        ax.set_title(title)
        grid(ax, "x")
        bars = ax.barh(range(3), values, height=0.52, color=[COLORS[b] for b in BACKENDS])
        ax.bar_label(bars, labels=[fmt.format(value) for value in values], padding=4)
        ax.set(xlim=(0, xmax), xlabel=units, yticks=range(3), yticklabels=[LABELS[b] for b in BACKENDS])
    axes[0].set_xticks((0, 6, 12, 18, 24))
    axes[0].invert_yaxis()
    save(fig, "synthetic-overview")


def synthetic_case_times(rows):
    fig, ax = plt.subplots(figsize=(9.4, 5.2), layout="constrained")
    cases = ("delivery-alpha", "delivery-beta", "seats-alpha", "seats-beta",
             "rates-alpha", "rates-beta", "ledger-alpha", "ledger-beta")
    times = {(r["case"], r["backend"]): float(r["elapsed_seconds"]) for r in rows if r["pass"] == "passage-1"}
    for offset, backend in zip((-0.23, 0, 0.23), BACKENDS, strict=True):
        ax.barh([i + offset for i in range(len(cases))], [times[case, backend] for case in cases],
                height=0.20, color=COLORS[backend], label=LABELS[backend])
    grid(ax, "x")
    ax.set(yticks=range(len(cases)), yticklabels=[case.replace("-alpha", " · defect").replace("-beta", " · control")
                                                   for case in cases],
           xlim=(0, 780), xlabel="End-to-end wall time (s)")
    ax.invert_yaxis()
    legend(fig, ax)
    save(fig, "synthetic-case-time")


def throughput(rows):
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.5), layout="constrained")
    for ax, metric, title, ymax in zip(
        axes, ("aggregate_tok_s", "aggregate_tok_s_per_node"),
        ("Whole-cluster throughput", "Throughput per DGX Spark"), (73, 17), strict=True,
    ):
        for backend, marker in zip(LOCAL, ("o", "s", "^"), strict=True):
            batch = {r["case"]: r for r in rows if r["backend"] == backend}
            values = [float(batch[case][metric]) for case in ("c1", "c2", "c4")]
            ax.plot((1, 2, 4), values, marker=marker, color=COLORS[backend],
                    linewidth=2.4, label=LABELS[backend])
        grid(ax)
        ax.set(title=title, xlabel="Concurrent requests", ylabel="Generated tokens/s",
               xticks=(1, 2, 4), ylim=(0, ymax))
    legend(fig, axes[0])
    save(fig, "local-throughput")


def context(rows):
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.65), layout="constrained", sharey=True)
    sizes = [4_096, 8_192, 16_384, 32_768, 65_536, 131_072]
    for passage, ax, title in zip(("1", "2"), axes, ("First request", "Immediate repeat"), strict=True):
        for backend, marker in zip(LOCAL, ("o", "s", "^"), strict=True):
            times = {int(r["target_tokens"]): float(r["ttft_s"]) for r in rows
                     if r["series"] == "same-text" and r["backend"] == backend and r["pass_number"] == passage}
            ax.plot(range(6), [times[size] for size in sizes], color=COLORS[backend],
                    label=LABELS[backend], marker=marker, linewidth=2.3,
                    linestyle="--" if backend == "firecrab" else "-")
        ax.set(title=title, xlabel="Nominal prompt size", yscale="log", ylim=(0.46, 235),
               xticks=range(6), xticklabels=[f"{size // 1_024}K" for size in sizes])
        ax.yaxis.set_major_locator(FixedLocator((0.5, 1, 3, 10, 30, 100, 200)))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
        ax.minorticks_off()
        grid(ax)
    axes[0].set_ylabel("Time to first token (s, log scale)")
    legend(fig, axes[0])
    save(fig, "context-ttft")


def speedbench(rows):
    fig, ax = plt.subplots(figsize=(9.4, 3.8), layout="constrained")
    categories = ("ALL", "agentic", "code", "longctx", "multilingual", "prose", "structured")
    captions = ("Overall", "Agentic", "Code", "Long context", "Multilingual", "Prose", "Structured")
    rates = {(r["category"], r["backend"]): float(r["median_tok_s"]) for r in rows}
    for shift, backend in ((-0.18, "kimi"), (0.18, "firecrab")):
        bars = ax.bar([i + shift for i in range(len(categories))], [rates[c, backend] for c in categories],
                      width=0.33, color=COLORS[backend], label=LABELS[backend])
        ax.bar_label(bars, fmt="%.1f", fontsize=8.5, padding=4)
    ax.set(xticks=range(len(categories)), xticklabels=captions, ylim=(0, 50),
           ylabel="Median decode throughput (tokens/s)")
    grid(ax)
    legend(fig, ax, 2)
    save(fig, "speedbench-quick")


def review_budget(rows):
    selected = [r for r in rows if r["case"] == "long-review-2" and r["backend"] == "kimi"]
    selected.sort(key=lambda r: int(r["output_cap"]))
    fig, ax = plt.subplots(figsize=(9.4, 2.85), layout="constrained")
    labels = [f'{int(r["output_cap"]):,} cap' for r in selected]
    spent = [int(r["generated_tokens"]) for r in selected]
    bars = ax.barh(labels, spent, height=0.47,
                   color=["#b3394e" if r["finish"] == "length" else COLORS["kimi"] for r in selected])
    ax.bar_label(bars, labels=[f'{n:,} · {r["finish"]}' for n, r in zip(spent, selected, strict=True)],
                 padding=6)
    ax.set(xlim=(0, 50_000), xlabel="Generated tokens")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}"))
    ax.invert_yaxis()
    grid(ax, "x")
    save(fig, "review-budget")


synthetic = read("measurements.csv")
synthetic_overview(synthetic)
synthetic_case_times(synthetic)
throughput(read("throughput.csv"))
context(read("context.csv"))
speedbench(read("speedbench-summary.csv"))
review_budget(read("review-aggregates.csv"))
