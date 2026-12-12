#!/usr/bin/env python3
"""Build the W&B report that shows the experiments side by side.

Three parts, each a set of bar charts over runs already in the project:

1. The three setups on the 280 new datasets, one row of charts per model
   (runs from scripts/log_setups_wandb.py).
2. The extra baselines on the 60 practice datasets, one row per model (same runs).
3. The settings study: the 32 matched setups of the pipeline (runs from scripts/log_sweep_wandb.py),
   so "10 ideas against 5" and "re-test on against off" are balanced comparisons.

    cd src/scorer && uv run --frozen --extra wandb --with wandb-workspaces python ../../scripts/make_wandb_report.py

With no argument it creates a new report and prints its address. With a report's address as the
argument it replaces that report's content. It reads nothing from run folders.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "scorer"))
from scorer import tracking  # noqa: E402

TITLE = "Honest Alpha: the setups side by side, and what tuning showed"
METRICS = [
    ("decoy_false_claim_rate", "Copy claimed: share of copy datasets (lower is better)"),
    ("false_positive_rate", "False finding on empty data: share (lower is better)"),
    ("power", "Real signals found: share (higher is better)"),
    ("cost_per_run", "Model-call cost per dataset, $ (lower is better)"),
]


def main() -> int:
    key = tracking.load_api_key()
    if not key:
        raise SystemExit("no W&B API key in ../secrets/honest-alpha.env")
    os.environ["WANDB_API_KEY"] = key
    import wandb
    import wandb_workspaces.reports.v2 as wr

    settings = tracking.load_settings()
    entity = settings.entity or wandb.Api().default_entity
    project = settings.project

    def grid(name: str, filters: str, groupby: str | None = None, metrics=METRICS, height: int = 7):
        """One row of bar charts over one set of runs. A metric may carry its own grouping as a third item."""
        width = 24 // len(metrics)
        panels = [wr.BarPlot(title=m[1], metrics=[m[0]], orientation="h", groupby=wr.Config(m[2] if len(m) > 2 else groupby),
                             groupby_aggfunc="mean", layout=wr.Layout(x=i * width, y=0, w=width, h=height))
                  for i, m in enumerate(metrics)]
        return wr.PanelGrid(runsets=[wr.Runset(entity=entity, project=project, name=name, filters=filters)], panels=panels, hide_run_sets=True)

    blocks = [
        wr.P("One W&B run here is one setup with one model over a whole set of datasets. Every chart shows totals per kind of "
             "dataset. No dataset-level answer is uploaded."),
        wr.H1("1. The three setups on the 280 new datasets"),
        wr.P("Setup 1 is OpenHands with no rules. Setup 2 is OpenHands with our three rules written in its prompt. Setup 3 is our "
             "harness, where the rules are code. Same model and same datasets in each row."),
    ]
    for model in ("Opus 5.5", "Haiku 5.5"):
        blocks += [wr.H2(f"Claude {model}"),
                   grid(f"new datasets, {model}", f"Config('datasets') = '280 new datasets' and Config('model') = '{model}'", "setup")]
    blocks += [wr.H1("2. More baselines on the 60 practice datasets"),
               wr.P("The vendors' own harnesses, Claude Code and Codex CLI, beside OpenHands and our harness. These are the "
                    "datasets we tuned on, so they flatter our harness. Codex ran on a subscription and reports no cost.")]
    for model in ("Opus 5.5", "Haiku 5.5", "gpt-6.1-sol"):
        blocks += [wr.H2(model),
                   grid(f"practice datasets, {model}", f"Config('datasets') = '60 practice datasets' and Config('model') = '{model}'",
                        "setup_and_harness", height=8)]
    # the 32 setups of the study, by name: a filter on the true/false config field matches nothing in a report
    in_study = sorted(r.config["variant"] for r in wandb.Api().runs(f"{entity}/{project}", filters={"jobType": "sweep-variant"})
                      if r.config.get("part_of_the_32_variant_screen") is True)
    study = "Config('variant') in [" + ", ".join(f"'{v}'" for v in in_study) + "]"
    blocks += [
        wr.H1("3. The settings study: 32 matched setups of our harness"),
        wr.P("Seven settings at two values each, in a balanced design on Haiku 5.5 and the 60 practice datasets. Each bar averages "
             "the 16 setups at one value of a setting, so the two bars differ in that setting alone."),
        wr.H2("The two settings that moved the results"),
        grid("settings study", study,
             metrics=[("power", "Ideas allowed, 10 or 5: real signals found (share)", "max_hypotheses"),
                      ("decoy_false_claim_rate", "Re-test step, on or off: copy claimed (share of copy datasets)", "net_of_claims")], height=8),
        wr.H2("What each of them left alone"),
        grid("settings study", study,
             metrics=[("false_claim_rate_all_cases", "Ideas allowed, 10 or 5: datasets with a false finding (share)", "max_hypotheses"),
                      ("power", "Re-test step, on or off: real signals found (share)", "net_of_claims")], height=7),
        wr.H2("A setting that moved little"),
        grid("settings study", study, "audit_wording",
             metrics=[("power", "Review wording, neutral or doubt: real signals found (share)"),
                      ("decoy_false_claim_rate", "Review wording, neutral or doubt: copy claimed (share)")], height=7),
    ]
    description = "Milestone 3: the baselines and our harness on the same datasets, and the settings study behind the locked design."
    if len(sys.argv) > 1:               # an existing report's address: replace its content, keep its address
        report = wr.Report.from_url(sys.argv[1])
        report.title, report.description, report.blocks, report.width = TITLE, description, blocks, "fluid"
    else:
        report = wr.Report(project=project, entity=entity, title=TITLE, description=description, blocks=blocks, width="fluid")
    report.save()
    print(report.url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
