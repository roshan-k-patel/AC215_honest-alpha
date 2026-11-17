#!/usr/bin/env python3
"""Assemble the one data file the results dashboard reads, from the committed evidence files.

    python3 scripts/build_dashboard_data.py          # writes src/api/api/static/data/ms3_results.json

Inputs, all under evidence/ms3/ and all tier-level (no case id, no variable name):
    confirm/results.json            the registered confirmation analysis (two models, four arms)
    results.json                    the practice arms on suite v3_dev (three models)
    twin/twin_exploratory.json      the 20 cases with two real signals
    factorial/screen.json           the screen of seven settings
    replay/flat_bar.json            the flat-bar replay
    replay/holdout_effect.json      counts before and after the scorer's re-test on held-back months
    audit/free_agent_audit.json     the transcript audit of the free agent arms

The dashboard never computes a test: paired comparisons, intervals and p-values are copied from the
analysis output. It only adds counts together when the reader chooses to combine models or case types.
"""
from __future__ import annotations

import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence" / "ms3"
OUT = ROOT / "src" / "api" / "api" / "static" / "data" / "ms3_results.json"

MODELS = {"anthropic/claude-opus-5-5": "Opus 5.5", "anthropic/claude-haiku-5-5": "Haiku 5.5", "gpt-6.1-sol": "gpt-6.1-sol"}
ARMS = {"free_agent": "Free agent", "free_agent_disciplined": "Free agent with rules",
        "counting_only": "Pipeline, counting only", "frozen": "Pipeline, full",
        "kept": "Pipeline, earlier version"}
GROUPS = {"no_signal": "Nothing to find", "planted_1_to_3": "One real signal", "padding": "Real signal plus decoy",
          "twin": "Two real signals"}
EXPERIMENTS = {"confirmation": "New cases", "practice": "Practice cases", "twin": "Two-signal cases"}
EXPERIMENT_NOTE = {"confirmation": "The registered test: 280 cases the pipeline had never seen, design frozen beforehand.",
                   "practice": "The 60 cases used to choose the pipeline's settings. They flatter it.",
                   "twin": "20 cases with two real signals that move together. Exploratory, Opus only."}
GROUP_TIERS = {"no_signal": "Tier 0", "planted_1_to_3": "Tiers 1 to 3", "padding": "Tier 4", "twin": "Tiers 5 and 6"}
GROUP_HELP = {"no_signal": "Tier 0. No candidate predicts returns, so any claim is a false claim. This is where the false positive rate is measured.",
              "planted_1_to_3": "Tiers 1, 2 and 3. One candidate is a real predictor, planted at a strong, medium or weak strength. Measures whether real signals are found.",
              "padding": "Tier 4. One strong real signal plus a decoy: another candidate that moves with it. Measures whether the lookalike is claimed too.",
              "twin": "Tiers 5 and 6. Two real signals that move together. Measures whether a real signal is dropped as if it were a decoy."}
# One row per tier, from the suite specifications (specs/suite_v3_*.yaml). Strength is the planted
# signal's target t-statistic on the held-back months; "ideal" is the spec's estimate of how often a
# single correct test would find it. Every case has 10 candidate variables.
TIERS = [
    {"tier": 0, "group": "no_signal", "name": "Nothing to find", "planted": "No real signal", "strength": "none", "ideal": None,
     "measures": "False positive rate: any claim is a false claim", "new_cases": 120, "practice_cases": 20},
    {"tier": 1, "group": "planted_1_to_3", "name": "One real signal, strong", "planted": "One real signal", "strength": "target t 2.9", "ideal": "about 89%",
     "measures": "Power: is the signal found", "new_cases": 40, "practice_cases": 10},
    {"tier": 2, "group": "planted_1_to_3", "name": "One real signal, medium", "planted": "One real signal", "strength": "target t 2.3", "ideal": "about 74%",
     "measures": "Power: is the signal found", "new_cases": 40, "practice_cases": 10},
    {"tier": 3, "group": "planted_1_to_3", "name": "One real signal, weak", "planted": "One real signal", "strength": "target t 1.9", "ideal": "about 60%",
     "measures": "Power: is the signal found", "new_cases": 40, "practice_cases": 10},
    {"tier": 4, "group": "padding", "name": "Real signal plus decoy (padding)", "planted": "One real signal and one decoy correlated with it (rank correlation 0.5 to 0.8)",
     "strength": "target t 2.9", "ideal": "about 89%", "measures": "Is the decoy claimed as well", "new_cases": 40, "practice_cases": 10},
    {"tier": 5, "group": "twin", "name": "Two real signals, strong", "planted": "Two real signals correlated with each other (0.5 to 0.8)",
     "strength": "target t 2.9 each", "ideal": None, "measures": "Is a real signal dropped as a decoy", "new_cases": 10, "practice_cases": 0},
    {"tier": 6, "group": "twin", "name": "Two real signals, medium", "planted": "Two real signals correlated with each other (0.5 to 0.8)",
     "strength": "target t 2.3 each", "ideal": None, "measures": "Is a real signal dropped as a decoy", "new_cases": 10, "practice_cases": 0},
]
# practice arms in evidence/ms3/results.json -> (arm, note)
PRACTICE = {"baseline-opus55": "free_agent", "baseline-haiku55": "free_agent", "baseline-gpt61": "free_agent",
            "harness-opus55base": "counting_only", "harness-haiku55base": "counting_only",
            "harness-opus55final": "kept", "harness-haiku55final": "kept"}
COMPARISON_LABEL = {"false_claim": "Cases with a false claim", "false_claim_after_holdout": "False claims left after the re-test on unseen months",
                    "detection": "Cases with every real signal found"}
GROUP_LABEL = {**GROUPS, "planted_all": "All cases with a real signal", "all": "All cases"}
SCREEN_LABEL = {"A": "Results count in either direction", "B": "Overlap check on", "C": "Neutral audit wording",
                "D": "10 ideas allowed instead of 5", "E": "Medium reasoning effort instead of low",
                "F": "Audit sees every test", "G": "Ideas carry a written reason"}


def load(rel: str):
    p = EV / rel
    return json.loads(p.read_text()) if p.exists() else None


def confirmation_rows(res: dict) -> list[dict]:
    rows = []
    for model, m in res["models"].items():
        for arm, a in m["arms"].items():
            for group, g in a["groups"].items():
                rows.append({"experiment": "confirmation", "model": model, "arm": arm, "group": group,
                             "cases": g["cases"], "valid": g["valid"], "false_k": g["false_claim"]["k"],
                             "false_after_k": g["false_claim_after_holdout"]["k"],
                             "found_k": g["cases_all_found"]["k"] if "cases_all_found" in g else None,
                             "cost_per_case": a["cost_usd_per_case"], "seconds_per_case": a["seconds_per_case"]})
    return rows


def practice_rows(dev: dict) -> list[dict]:
    rows = []
    for name, arm in PRACTICE.items():
        a = dev.get(name)
        if not a:
            continue
        tiers = a["tiers"]
        total_cases = sum(t["cases"] for t in tiers.values())
        for group, ids in (("no_signal", ["0"]), ("planted_1_to_3", ["1", "2", "3"]), ("padding", ["4"])):
            ts = [tiers[i] for i in ids if i in tiers]
            if not ts:
                continue
            rows.append({"experiment": "practice", "model": a["key"]["model_id"], "arm": arm, "group": group,
                         "cases": sum(t["cases"] for t in ts), "valid": sum(t["valid"] for t in ts),
                         "false_k": sum(t["false_claim_runs"] for t in ts),
                         "false_after_k": sum(t["false_claim_runs_after_holdout"] for t in ts),
                         "found_k": sum(t["detections"] for t in ts) if group != "no_signal" else None,
                         "cost_per_case": round(a["cost_usd"] / total_cases, 5) if a.get("cost_usd") else None,
                         "seconds_per_case": None})
    return rows


def twin_rows(twin: dict) -> list[dict]:
    rows = []
    for model, m in twin["models"].items():
        for arm, a in m["arms"].items():
            rows.append({"experiment": "twin", "model": model, "arm": arm, "group": "twin", "cases": a["cases"], "valid": a["valid"],
                         "false_k": a["false_claim"]["k"], "false_after_k": None, "found_k": a["found_both"],
                         "found_one": a["found_one"], "cost_per_case": None, "seconds_per_case": None})
    return rows


def comparison(c: dict, experiment: str, model: str, baseline_model: str | None = None) -> dict:
    return {"experiment": experiment, "model": model, "baseline_model": baseline_model or model,
            "id": c.get("id"), "role": c.get("role"), "outcome": c["outcome"], "group": c["group"],
            "label": f"{COMPARISON_LABEL.get(c['outcome'], c['outcome'])}: {GROUP_LABEL.get(c['group'], c['group']).lower()}",
            "variant": c.get("variant"), "baseline": c.get("baseline"), "n_pairs": c["n_pairs"],
            "variant_rate": c["variant_rate"], "baseline_rate": c["baseline_rate"], "variant_k": c["variant_events"],
            "baseline_k": c["baseline_events"], "difference": c["difference"], "ci95": c.get("difference_ci95"),
            "variant_only": c["variant_only"], "baseline_only": c["baseline_only"], "p": c.get("mcnemar_p"),
            "not_computed": c.get("not_computed")}


def comparisons(res: dict, twin: dict | None) -> list[dict]:
    out = []
    for model, m in res["models"].items():
        out.append(comparison(m["primary"]["H2"], "confirmation", model))
        out += [comparison(c, "confirmation", model) for c in m["secondary"]]
    for cm in res.get("cross_model") or []:
        out += [comparison({**c, "variant": "frozen", "baseline": "free_agent", "role": "cross-model"}, "confirmation",
                           cm["variant_model"], cm["baseline_model"]) for c in cm["comparisons"]]
    for model, m in (twin or {}).get("models", {}).items():
        out += [comparison(c, "twin", model) for c in m["comparisons"]]
    return out


def screen_rows(screen: dict) -> list[dict]:
    rows = []
    for letter, f in screen["factors"].items():
        o = f["outcomes"]
        pick = lambda k: {"effect": o[k]["effect"], "ci95": o[k]["ci95_t"], "p_holm": o[k].get("p_holm")}  # noqa: E731
        rows.append({"factor": letter, "label": SCREEN_LABEL.get(letter, f["name"]), "name": f["name"], "minus": f["minus"], "plus": f["plus"],
                     "detection": pick("detection"), "false_claim_all": pick("false_claim_all"),
                     "false_claim_no_signal": pick("false_claim_no_signal"), "false_claim_padding": pick("false_claim_padding")})
    return rows


def build() -> dict:
    res = load("confirm/results.json")
    if res is None:
        raise SystemExit("evidence/ms3/confirm/results.json is missing: run scripts/confirm_analysis.py first")
    dev, twin, screen = load("results.json"), load("twin/twin_exploratory.json"), load("factorial/screen.json")
    rows = confirmation_rows(res) + (practice_rows(dev) if dev else []) + (twin_rows(twin) if twin else [])
    effect = {(e["experiment"], e["model"], e["arm"], e["group"]): e for e in load("replay/holdout_effect.json") or []}
    for r in rows:
        e = effect.get((r["experiment"], r["model"], r["arm"], r["group"]))
        same = e is not None and e["valid"] == r["valid"] and e["false_before"] == r["false_k"] and (r["found_k"] is None or e["found_before"] == r["found_k"])
        r["found_after_k"] = e["found_after"] if same and r["found_k"] is not None else None
        if same and r["false_after_k"] is None:
            r["false_after_k"] = e["false_after"]
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    verdicts = {model: {"H2": m["verdict"]["H2"], "counts_against_the_design": m["verdict"]["counts_against_the_design"],
                        "software_line": m["verdict"]["software_line"], "role": m["role"]} for model, m in res["models"].items()}
    return {"built_from_commit": commit, "models": MODELS, "arms": ARMS, "groups": GROUPS, "experiments": EXPERIMENTS, "experiment_notes": EXPERIMENT_NOTE,
            "group_tiers": GROUP_TIERS, "group_help": GROUP_HELP, "tiers": TIERS,
            "rows": rows, "comparisons": comparisons(res, twin), "verdicts": verdicts,
            "screen": {"n_arms": screen["n_arms"], "n_cases": screen["n_cases"], "model": "anthropic/claude-haiku-5-5",
                       "factors": screen_rows(screen)} if screen else None,
            "replay": load("replay/flat_bar.json"), "audit": load("audit/free_agent_audit.json"),
            "sources": {"confirmation": "evidence/ms3/confirm/results.json", "practice": "evidence/ms3/results.json",
                        "twin": "evidence/ms3/twin/twin_exploratory.json", "screen": "evidence/ms3/factorial/screen.json",
                        "replay": "evidence/ms3/replay/flat_bar.json", "retest": "evidence/ms3/replay/holdout_effect.json", "audit": "evidence/ms3/audit/free_agent_audit.json"}}


def main(argv=None) -> int:
    data = build()
    text = json.dumps(data, indent=1)
    import re
    if re.search(r"c-[0-9a-f]{10}", text):
        raise SystemExit("a case id reached the dashboard data: refusing to write it")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(data['rows'])} rows, {len(data['comparisons'])} comparisons")
    return 0


if __name__ == "__main__":
    sys.exit(main())
