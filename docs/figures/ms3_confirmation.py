"""The confirmation on fresh cases as one figure, drawn from the registered analysis output.

    uv run --project src/scorer --frozen --with matplotlib python docs/figures/ms3_confirmation.py

Reads evidence/ms3/confirm/results.json (written by scripts/confirm_analysis.py) and writes
evidence/ms3/confirm/confirmation.png. It computes nothing: every bar and interval is a number
already in that file. Tier-level counts only.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "evidence" / "ms3" / "confirm" / "results.json"
OUT = ROOT / "evidence" / "ms3" / "confirm" / "confirmation.png"
INK, MUTED, AXIS, ACCENT, ACCENT2 = "#0b0b0b", "#52514e", "#c3c2b7", "#2a78d6", "#eb6834"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Latin Modern Roman", "CMU Serif", "DejaVu Serif"], "font.size": 11,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": MUTED, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8, "figure.dpi": 220, "savefig.dpi": 220,
    "savefig.facecolor": "white", "axes.facecolor": "white",
})

ARMS = [("free_agent", "Free\nagent", MUTED), ("free_agent_disciplined", "Free agent,\nrules in brief", ACCENT2),
        ("frozen", "Frozen\ndesign", ACCENT)]
PANELS = [("padding", "false_claim", "False claims, padding cases"),
          ("no_signal", "false_claim", "False claims, no-signal cases"),
          ("planted_1_to_3", "cases_all_found", "Every planted signal found, tiers 1 to 3")]
MODEL = {"anthropic/claude-opus-5-5": "Opus 5.5 (primary)", "anthropic/claude-haiku-5-5": "Haiku 5.5 (replication)"}


def main() -> int:
    res = json.loads(SRC.read_text())
    models = [m for m in MODEL if m in res["models"]]
    fig, axes = plt.subplots(len(models), len(PANELS), figsize=(11.5, 3.5 * len(models)), squeeze=False)
    for r, m in enumerate(models):
        arms = res["models"][m]["arms"]
        for c, (group, field, title) in enumerate(PANELS):
            ax = axes[r][c]
            for x, (arm, label, color) in enumerate(ARMS):
                cell = arms[arm]["groups"][group][field]
                y, (lo, hi) = 100 * cell["rate"], cell["ci95"]
                ax.bar(x, y, width=0.56, color=color, zorder=2)
                ax.plot([x, x], [100 * lo, 100 * hi], color=INK, lw=0.9, zorder=3)
                ax.text(x, 100 * hi + 2.5, f"{cell['k']} of {cell['n']}", ha="center", va="bottom", fontsize=9.5, color=INK)
            ax.set_xticks(range(len(ARMS)))
            ax.set_xticklabels([a[1] for a in ARMS], fontsize=9.5)
            top = 112 if field == "cases_all_found" else 62
            ax.set_ylim(0, top)
            ax.set_yticks(range(0, 101, 25) if field == "cases_all_found" else range(0, 61, 20))
            ax.set_yticklabels([f"{t}%" for t in ax.get_yticks()])
            ax.tick_params(axis="x", length=0)
            ax.set_title(f"{title}\n{MODEL[m]}", loc="left", fontsize=11)
            if group == "no_signal":
                ax.axhline(5, color=INK, lw=0.7, ls=(0, (4, 3)), zorder=1)
                ax.text(2.42, 6, "5%", ha="right", va="bottom", fontsize=8.5, color=MUTED)
    h2 = res["models"][models[0]]["primary"]["H2"]
    fig.text(0.01, 0.005,
             f"280 fresh cases, one run per case; bars are counts over cases, lines are 95% intervals (Clopper-Pearson). "
             f"Registered primary test (Opus, padding, frozen design against free agent): exact McNemar p = {h2['mcnemar_p']:.3f}.",
             fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1), h_pad=2.2, w_pad=2.0)
    fig.savefig(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
