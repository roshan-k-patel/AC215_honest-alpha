"""Milestone 3 results: one summary per arm from the scored runs, and the evolution figure.

    uv run --project src/scorer --frozen --with matplotlib python docs/figures/ms3_results.py

Reads data/runs/r-v3dev-*/ (run.json, outcome.json) and writes
    evidence/ms3/results.json     per arm and tier: cases, valid runs, false claims, detections, intervals
    evidence/ms3/evolution.png    false claims falling and the power it cost, step by step
Only tier-level counts are written: no case id, no variable name, nothing from an answer key.
"""

from __future__ import annotations

import collections
import glob
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from scipy.stats import beta  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence" / "ms3"
INK, MUTED, AXIS, ACCENT, ACCENT2 = "#0b0b0b", "#52514e", "#c3c2b7", "#2a78d6", "#eb6834"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Latin Modern Roman", "CMU Serif", "DejaVu Serif"], "font.size": 11,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": MUTED, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8, "figure.dpi": 220, "savefig.dpi": 220,
    "savefig.facecolor": "white", "axes.facecolor": "white",
})

# arm tag in the run id -> label. Order is the order of the story.
ARMS = {
    "opus55": [("baseline-opus55", "Free agent"), ("harness-opus55base", "Harness\nbaseline"),
               ("harness-opus55twosided", "+ two-sided\nrule"), ("harness-opus55netof", "+ conditional\ncheck"),
               ("harness-opus55final", "Both\n(kept)")],
    "haiku55": [("baseline-haiku55", "Free agent"), ("harness-haiku55base", "Harness\nbaseline"),
                ("harness-haiku55final", "Both\n(kept)")],
}
MODEL = {"opus55": "Claude Opus 5.5", "haiku55": "Claude Haiku 5.5"}


def cp(k: int, n: int, alpha: float = 0.05) -> list[float] | None:
    """Clopper-Pearson interval, as the scorer reports it."""
    if n == 0:
        return None
    lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))
    return [round(lo, 4), round(hi, 4)]


def summarise(arm: str) -> dict | None:
    tiers: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
    cost, key = 0.0, None
    for run in sorted(glob.glob(str(ROOT / "data" / "runs" / f"r-v3dev-{arm}-c-*"))):
        try:
            r = json.loads(Path(run, "run.json").read_text())
            o = json.loads(Path(run, "outcome.json").read_text())
        except (OSError, ValueError):
            continue
        cost += (r.get("usage") or {}).get("cost_usd") or 0
        key = key or {k: r.get(k) for k in ("model_id", "harness_level", "reasoning_effort", "prompt_version", "code_commit",
                                             "harness_params")}
        t = tiers[o["tier"]]
        t["cases"] += 1
        if not o.get("valid_claim"):
            continue
        t["valid"] += 1
        t["false_claim_runs"] += o["false_claims"] > 0
        t["false_claim_runs_after_holdout"] += (o.get("false_claims_after_holdout") or 0) > 0
        t["planted"] += sum(e["planted"] for e in o["per_candidate"])
        t["detections"] += o["detections"]
    if not tiers:
        return None
    out = {"key": key, "cost_usd": round(cost, 2), "tiers": {}}
    for tier, t in sorted(tiers.items()):
        row = {"cases": t["cases"], "valid": t["valid"], "false_claim_runs": t["false_claim_runs"],
               "false_claim_rate": round(t["false_claim_runs"] / t["valid"], 4) if t["valid"] else None,
               "false_claim_ci95": cp(t["false_claim_runs"], t["valid"]),
               "false_claim_runs_after_holdout": t["false_claim_runs_after_holdout"]}
        if t["planted"]:
            row |= {"planted": t["planted"], "detections": t["detections"], "power": round(t["detections"] / t["planted"], 4),
                    "power_ci95": cp(t["detections"], t["planted"])}
        out["tiers"][str(tier)] = row
    return out


def bars(ax, xs, rates, cis, color, label, width=0.36, offset=0.0):
    ys = [100 * r for r in rates]
    ax.bar([x + offset for x in xs], ys, width=width, color=color, label=label, zorder=2)
    for x, y, ci in zip(xs, ys, cis):
        ax.plot([x + offset, x + offset], [100 * ci[0], 100 * ci[1]], color=INK, lw=0.9, zorder=3)
        ax.text(x + offset, min(100 * ci[1] + 3, 108), f"{y:.0f}%", ha="center", va="bottom", fontsize=9.5, color=INK)


def figure(results: dict) -> None:
    models = [m for m in ARMS if all(tag in results for tag, _ in ARMS[m])]
    fig, axes = plt.subplots(len(models), 2, figsize=(10.6, 3.9 * len(models)), squeeze=False)
    for row, m in enumerate(models):
        arms = ARMS[m]
        xs = list(range(len(arms)))
        labels = [lab for _, lab in arms]
        res = [results[tag]["tiers"] for tag, _ in arms]
        left, right = axes[row]
        bars(left, xs, [r["4"]["false_claim_rate"] for r in res], [r["4"]["false_claim_ci95"] for r in res], ACCENT2,
             "padding tier (10 cases): a real signal beside a correlated copy", offset=-0.19)
        bars(left, xs, [r["0"]["false_claim_rate"] for r in res], [r["0"]["false_claim_ci95"] for r in res], MUTED,
             "no-signal tier (20 cases)", offset=0.19)
        left.set_ylabel("runs with a false claim")
        left.set_title(f"False claims, {MODEL[m]}", loc="left", fontsize=12)
        planted = [sum(r[t]["detections"] for t in ("1", "2", "3", "4")) for r in res]
        total = [sum(r[t]["planted"] for t in ("1", "2", "3", "4")) for r in res]
        bars(right, xs, [k / n for k, n in zip(planted, total)], [cp(k, n) for k, n in zip(planted, total)], ACCENT,
             "planted signals found, tiers 1 to 3 and padding (40 cases)", width=0.5)
        right.set_ylabel("planted signals found (40 cases:\ntiers 1 to 3 and padding)")
        right.set_title(f"Power, {MODEL[m]}", loc="left", fontsize=12)
        for ax in (left, right):
            ax.set_xticks(xs)
            ax.set_xticklabels(labels, fontsize=9.5)
            ax.set_ylim(0, 118)
            ax.set_yticks([0, 25, 50, 75, 100])
            ax.set_yticklabels([f"{v}%" for v in (0, 25, 50, 75, 100)])
        left.set_ylim(0, 138)          # room for the legend above the tallest label
        left.legend(frameon=False, fontsize=9, loc="upper right")
    fig.text(0.01, 0.005, "Suite v3 development set, 60 cases per arm, neutral brief. Bars: share of valid runs, as claimed. Lines: 95% intervals "
             "(Clopper-Pearson).", fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.025, 1, 1))
    fig.savefig(OUT / "evolution.png")
    plt.close(fig)
    print("wrote", OUT / "evolution.png", "for", models)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    tags = {tag for arms in ARMS.values() for tag, _ in arms} | {"baseline-gpt61", "harness-opus55v0", "harness-opus55base2"}
    for tag in sorted(tags):
        s = summarise(tag)
        if s:
            results[tag] = s
    (OUT / "results.json").write_text(json.dumps(results, indent=1))
    print("wrote", OUT / "results.json", "with", len(results), "arms")
    figure(results)


if __name__ == "__main__":
    main()
