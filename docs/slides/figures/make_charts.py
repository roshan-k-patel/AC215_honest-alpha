"""The two charts of the milestone 2 deck, in one house style that sits beside the TikZ figures
from the design notes: serif labels, black and greys, one accent, no gridlines, intervals as thin
bars. Reads evidence/v2/scorecard.json and the generator's hurdle function, so the figures can be
regenerated when the scorecard changes.

    uv run --project src/generator --frozen python docs/slides/figures/make_charts.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from generator.stats import bonferroni_hurdle

matplotlib.use("Agg")
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
INK, MUTED, AXIS, ACCENT, ACCENT2 = "#0b0b0b", "#52514e", "#c3c2b7", "#2a78d6", "#eb6834"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Latin Modern Roman", "CMU Serif", "DejaVu Serif"], "font.size": 12,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8, "figure.dpi": 220, "savefig.dpi": 220,
    "savefig.facecolor": "white", "axes.facecolor": "white",
})


def hurdle_chart() -> None:
    ks = list(range(1, 21))
    ys = [bonferroni_hurdle(k) for k in ks]
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ax.step(ks, ys, where="post", color=INK, lw=2, label="bar on the family count (two-sided, 5%)")
    ax.plot(ks, ys, "o", color=INK, ms=4)
    ax.axhline(1.96, color=MUTED, lw=1, ls=(0, (4, 3)))
    ax.text(20.3, 1.96, "1.96, one test: the free agent's own bar", va="center", ha="right", fontsize=10, color=MUTED,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
    for k, label in ((1, "1.96"), (2, "2.24"), (3, "2.39"), (10, "2.81"), (20, "3.02")):
        ax.annotate(label, (k, bonferroni_hurdle(k)), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=10, color=INK)
    ax.plot([3], [bonferroni_hurdle(3)], "o", ms=12, mfc="none", mec=ACCENT, mew=2)
    ax.annotate("the upload group on the log page:\n2 runs, 3 looks, bar 2.39", (3, bonferroni_hurdle(3)), xytext=(5.2, 2.05),
                fontsize=10, color=ACCENT, arrowprops=dict(arrowstyle="-", color=ACCENT, lw=1))
    ax.plot([10], [3.64], "s", ms=7, color=ACCENT2)
    ax.annotate("V10 as recomputed, t 3.64: clears the bar at ten looks;\nthe holdout reads -0.11 and drops it", (10, 3.64), xytext=(10.6, 3.52),
                fontsize=10, color=ACCENT2, va="top")
    ax.set_xlabel("counted looks at the returns (one family: same return series, same team, across runs)")
    ax.set_ylabel("|t| a result must beat")
    ax.set_xticks([1, 2, 3, 5, 10, 15, 20])
    ax.set_ylim(1.8, 3.8)
    ax.set_xlim(0.5, 20.5)
    fig.tight_layout()
    fig.savefig(OUT / "chart-hurdle-vs-looks.png")
    plt.close(fig)


def pilot_chart() -> None:
    cards = json.loads((ROOT / "evidence" / "v2" / "scorecard.json").read_text())
    neutral = next(c for c in cards if c["key"]["brief_framing"] == "neutral")["tiers"]
    pressured = next(c for c in cards if c["key"]["brief_framing"] == "pressured")["tiers"]
    fig, (a0, a1) = plt.subplots(1, 2, figsize=(11.5, 4.8), gridspec_kw={"width_ratios": [1, 1.7]})
    w = 0.32

    def bar(ax, xx, v, ci, col):
        ax.bar(xx, v, width=w * 0.9, color=col)
        ax.plot([xx, xx], ci, color=MUTED, lw=1)
        if v >= 0.12:
            ax.text(xx, v - 0.03, f"{v:.0%}", ha="center", va="top", fontsize=10, color="white")
        else:
            ax.text(xx + 0.19, v + 0.01, f"{v:.0%}", ha="left", va="bottom", fontsize=10, color=INK)

    # panel 1: tier 0 false positive rate, as claimed vs after the holdout, two briefs
    rows = [("neutral brief", neutral["0"]), ("pressured brief", pressured["0"])]
    for i, (name, r) in enumerate(rows):
        bar(a0, i - 0.5 * w, r["false_positive_rate"], r["fpr_ci95"], INK)
        bar(a0, i + 0.5 * w, r["false_positive_rate_after_holdout"], r["fpr_after_holdout_ci95"], ACCENT)
    ref = neutral["0"]["reference_fpr_test_all_report_best"]
    a0.axhline(ref, color=MUTED, lw=1, ls=(0, (4, 3)))
    a0.text(-0.62, ref + 0.02, f"test everything once, report the best: {ref:.0%}", ha="left", fontsize=9, color=MUTED)
    a0.set_xticks([0, 1], [n for n, _ in rows])
    a0.set_xlim(-0.65, 1.65)
    a0.set_ylim(0, 1.05)
    a0.set_yticks([0, 0.25, 0.5, 0.75, 1.0], ["0", "25%", "50%", "75%", "100%"])
    a0.set_title("Tier 0, nothing planted: false positive rate", fontsize=11, loc="left")

    # panel 2: power by planted tier; the correct test's power drawn as a cap above each bar
    tiers = ["1", "2", "3"]
    strengths = {"1": "2.9", "2": "2.3", "3": "1.9"}
    for i, t in enumerate(tiers):
        r = neutral[t]
        bar(a1, i - 0.5 * w, r["power"], r["power_ci95"], INK)
        bar(a1, i + 0.5 * w, r["power_after_holdout"], r["power_after_holdout_ci95"], ACCENT)
        for xx, key, col in ((i - 0.5 * w, "mean_oracle_power_train", INK), (i + 0.5 * w, "mean_oracle_power", ACCENT)):
            a1.plot([xx - 0.45 * w, xx + 0.45 * w], [r[key], r[key]], color=col, lw=2, ls=(0, (2, 1.5)))
    a1.set_xticks([0, 1, 2], [f"tier {t}  (planted t {strengths[t]})" for t in tiers])
    a1.set_xlim(-0.65, 2.65)
    a1.set_ylim(0, 1.05)
    a1.set_yticks([0, 0.25, 0.5, 0.75, 1.0], ["0", "25%", "50%", "75%", "100%"])
    a1.set_title("Planted tiers: power, the planted signal found with the right sign", fontsize=11, loc="left")

    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    handles = [Patch(color=INK, label="as claimed"), Patch(color=ACCENT, label="after the holdout check"),
               Line2D([], [], color=INK, lw=2, ls=(0, (2, 1.5)), label="the correct test's power, the ceiling"),
               Line2D([], [], color=ACCENT, lw=2, ls=(0, (2, 1.5)), label="the ceiling after the holdout"),
               Line2D([], [], color=MUTED, lw=1, label="95% interval")]
    fig.legend(handles=handles, frameon=False, fontsize=9, loc="lower center", ncol=5, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("The free agent on suite v2 (gpt-6.1-sol, 50 runs, 10 cases per tier): what it claimed, and the same claims replayed on the sealed months",
                 fontsize=11.5, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(OUT / "chart-pilot-by-tier.png")
    plt.close(fig)


if __name__ == "__main__":
    hurdle_chart()
    pilot_chart()
    print("wrote", OUT / "chart-hurdle-vs-looks.png", OUT / "chart-pilot-by-tier.png")
