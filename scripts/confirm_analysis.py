#!/usr/bin/env python3
"""The confirmation analysis (docs/ms3-confirmation-plan.md), written before any confirmation run.

    uv run --project src/scorer --frozen python scripts/confirm_analysis.py \\
        --arms evidence/ms3/confirm/arms.json --primary-model anthropic/claude-opus-5-5 \\
        [--out-dir evidence/ms3/confirm] [--reference <suite validity json>] \\
        [--wandb | --wandb-offline] [--suite data/suite/<v> ...]

Input. `arms.json` names, for each model, the run-id prefixes of each arm: one prefix per suite, run
folders being data/runs/<prefix><case id>, each scored. An arm may carry `replicates`, a list of
lists of prefixes; replicate 1 is the primary. Either shape is read:

    {"arms": [{"arm": "frozen", "model": "<model>", "prefixes": ["r-...-", "r-...-"]},
              {"arm": "free_agent", "model": "<model>", "replicates": [["r-...-"], ["r-...-"]]}]}
    {"models": {"<model>": {"frozen": ["r-...-"], "free_agent": {"replicates": [["r-...-"], ["r-...-"]]}}}}

Arms: `free_agent`; `free_agent_disciplined` (the free agent given a brief that states the
pipeline's three rules in prose); `counting_only` (the pipeline with counting alone, run on padding
cases); `frozen` (the frozen design).

The script refuses to run, and says why, when:
    the arms file is missing, or a prefix has no scored run;
    a prefix does not end with '-', is listed twice, or shares a run folder with another prefix;
    two run folders in one replicate of an arm are for the same case (a relaunch goes into the same
    run folder, so this means two arms or two attempts were listed together);
    a run was made with a model other than the one the arms file names for its arm.
It prints how many runs it found per arm, scored, invalid or unscored, with the number of suite
builds and code commits among them, and warns when an arm's runs carry more than one code commit.

Unit and pooling. The case is the unit, and a case is named by its suite build and its case id
together. Cases are pooled by tier across suites, using the prefixes in arms.json: no signal
(tier 0), planted (tiers 1 to 3), padding (tier 4, a real signal beside a correlated copy). Each
suite is also reported on its own. Tiers 5 and 6 are left out of everything below (see
"Exploratory").

The one primary test, on the model named by --primary-model:
    H2  frozen against free_agent, runs with a false claim, padding cases.
Exact McNemar, two-sided, 5% level. A pair is used only when both runs have a valid claim; dropped
pairs are counted.

No-signal cases are estimated and are no longer a test between the two arms. The pipeline's bar is
two-sided Bonferroni at 5%, so by construction it may make a false claim on up to about 5% of
no-signal cases, and the free agent's rate has been 5 to 10%; a paired test between them has little
power. Reported: each arm's rate with a Clopper-Pearson 95% interval; the paired difference frozen
minus free_agent with a Newcombe interval and the McNemar p, as an estimate; and a one-sided exact
binomial test of the frozen design's rate against 5% (H0: the rate is at most 5%). With --reference,
the count the mechanical Bonferroni rule gives on the same suites is printed beside them.

Secondary, each with the paired difference (frozen minus the other arm), a Newcombe 95% interval and
the exact McNemar p, none adjusted:
    frozen against free_agent_disciplined, false claims, no-signal and padding cases
    frozen against counting_only, false claims, padding cases (what the conditional check adds)
    detection, frozen against free_agent and against free_agent_disciplined, tiers 1 to 3, padding, pooled
    false claims left after the scorer's holdout replay (computed only when every valid run in the
    comparison has a replay; otherwise the output says it was not computed)
    every comparison again for each other model, as a replication (models are never pooled)
    the frozen design on another model against the free agent on the primary model, same cases
    cost and seconds per case per arm
Where an arm has a second replicate: the cases on which its two replicates differ, per tier; the
primary test and the no-signal estimates again with replicate 2, as a robustness check; and the
share of no-signal cases with a false claim in either replicate.

Sensitivity: the primary test again with an invalid frozen run counted as "no claim".

Verdict, by these rules and no others. Each is decided on whole counts and on the exact p-value,
never on a rounded number:
    H2 is "confirmed" if p is below 0.05 and the frozen design has fewer padding false claims;
    otherwise "not confirmed".
    The result "counts against the design" if any of these holds: H2 is not confirmed; the frozen
    design's no-signal rate is above 5% by the one-sided exact test at the 5% level; the frozen
    design's no-signal rate is above the free agent's; the paired loss in planted signals found in
    tiers 1 to 3 (frozen minus free_agent) is worse than minus 15 percentage points.
    The result "counts against the need for software" if the disciplined free agent's padding
    false-claim rate is within 5 percentage points of the frozen design's, or lower, and the McNemar
    test between them has p of at least 0.05. The line is printed either way, with the numbers.

Exploratory. Tiers 5 and 6 (two real, correlated signals in a case) are a new tier that its owner has
not reviewed. They are no part of the registered output. If arms.json has a top-level key
`exploratory_twin` (the same shape as the arms), its results go to <out-dir>/twin_exploratory.json
and to a separate section of analysis.md headed "Exploratory".

Outputs: <out-dir>/results.json and <out-dir>/analysis.md. Both hold counts by tier group only: no
case id and no variable name.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from scipy.stats import binom

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analysis_common import (ROOT, NO_SIGNAL, PADDING, PLANTED_1_TO_3, Run, bare_model, check_prefixes, exact_p,  # noqa: E402
                             forbidden_from_suites, interval, load_prefix, one_per_case, paired_binary, pct, pval, rate, read_json,
                             rnd, run_folders)

ARMS = ("free_agent", "free_agent_disciplined", "counting_only", "frozen")
ARM_LABEL = {"free_agent": "Free agent", "free_agent_disciplined": "Free agent, given the pipeline's rules in prose",
             "counting_only": "Pipeline, counting only", "frozen": "Frozen design"}
GROUPS = ("no_signal", "planted_1_to_3", "padding")
GROUP_LABEL = {"no_signal": "No-signal cases", "planted_1_to_3": "Planted cases, tiers 1 to 3", "padding": "Padding cases",
               "planted_all": "All planted cases (tiers 1 to 4)", "all": "All cases", "twin": "Cases with two real signals"}
TWIN_HEADING = "Exploratory: correlated real signals (new tier, not reviewed by its owner)"
ALPHA = 0.05
NULL_RATE = 0.05            # the rate the pipeline's bar allows on no-signal cases
# The two bounds below are applied to whole counts, so a case exactly on a bound always falls the same way:
#   margin:  20 * (disciplined events - frozen events) <= pairs       5 points or less counts as "no worse"
#   loss:    20 * (free agent found - frozen found) > 3 * pairs       more than 15 points counts against the design
SOFTWARE_MARGIN = 0.05
MAX_POWER_LOSS = -0.15


# ---- reading ---------------------------------------------------------------------------------------

def _replicates(spec) -> list[list[str]]:
    """An arm's replicates from any accepted form: a list of prefixes, {"prefixes": [...]},
    or {"replicates": [[...], [...]]}."""
    if isinstance(spec, dict):
        if spec.get("replicates"):
            return [[str(p) for p in rep] for rep in spec["replicates"]]
        return [[str(p) for p in spec.get("prefixes") or []]]
    return [[str(p) for p in spec]]


def _arm_map(block) -> dict[str, dict[str, list[list[str]]]]:
    """{model: {arm: [replicate 1 prefixes, replicate 2 prefixes, ...]}} from either shape."""
    models: dict[str, dict[str, list[list[str]]]] = {}
    if isinstance(block, list):
        for a in block:
            arm = str(a.get("arm") or a.get("name"))
            if arm in models.get(str(a["model"]), {}):
                raise SystemExit(f"the arm {arm} of {a['model']} is listed twice; put its runs under one entry (use `replicates`)")
            models.setdefault(str(a["model"]), {})[arm] = _replicates(a)
    elif isinstance(block, dict):
        for model, arms in (block.get("models") or block).items():
            if not isinstance(arms, dict):
                continue
            for arm, spec in arms.items():
                models.setdefault(str(model), {})[str(arm)] = _replicates(spec)
    return models


def read_arms(path: Path) -> tuple[dict, dict, str | None]:
    """(registered arms, exploratory twin arms, the primary model named in the file).
    The one place that knows the shape of arms.json."""
    d = json.loads(path.read_text())
    models = _arm_map(d["arms"]) if isinstance(d.get("arms"), list) else {}
    for m, arms in _arm_map({"models": d.get("models") or {}}).items():
        for arm, reps in arms.items():
            if arm in models.get(m, {}):
                raise SystemExit(f"{path}: the arm {arm} of {m} is given under both `arms` and `models`")
            models.setdefault(m, {})[arm] = reps
    twin = _arm_map(d.get("exploratory_twin")) if d.get("exploratory_twin") else {}
    for block in (models, twin):
        unknown = sorted({arm for arms in block.values() for arm in arms} - set(ARMS))
        if unknown:
            raise SystemExit(f"{path}: unknown arm name(s) {', '.join(unknown)}; expected {', '.join(ARMS)}")
    if not models:
        raise SystemExit(f"{path}: no arms")
    return models, twin, d.get("primary_model")


def prefix_entries(models: dict, twin: dict) -> list[tuple[str, str]]:
    """Every prefix of the arms file with what it is listed for."""
    out = [(f"{m}, {arm}, replicate {i + 1}", p) for m, arms in models.items() for arm, reps in arms.items()
           for i, rep in enumerate(reps) for p in rep]
    out += [(f"{m}, {arm}, exploratory twin", p) for m, arms in twin.items() for arm, reps in arms.items() for rep in reps for p in rep]
    return out


def read_reference(path: Path) -> dict | None:
    """The number of no-signal cases on which the mechanical Bonferroni rule makes a false claim, from
    a report of scripts/suite_validity.py: the pooled figure when the report has one, else the sum
    over its suites. Read from reference_procedures -> "0" -> bonferroni -> cases_with_a_false_claim.
    Returns None when the file holds no such figure."""
    d = read_json(path)
    if not isinstance(d, dict):
        return None
    report = d["report"] if isinstance(d.get("report"), dict) else d

    def pick(rep) -> tuple[int, int] | None:
        if not isinstance(rep, dict):
            return None
        e = (((rep.get("reference_procedures") or {}).get("0") or {}).get("bonferroni") or {}).get("cases_with_a_false_claim")
        return (e["k"], e["n"]) if isinstance(e, dict) and isinstance(e.get("k"), int) and isinstance(e.get("n"), int) else None

    parts = [pick(report.get("_pooled"))] if pick(report.get("_pooled")) else None
    scope = "pooled over the suites of the report"
    if not parts:
        one = pick(report)                     # the file of one suite
        parts = [one] if one else [p for name, rep in report.items() if not str(name).startswith("_") and (p := pick(rep))]
        scope = "for the one suite of the report" if one else "summed over the suites of the report"
    if not parts:
        return None
    k, n = sum(p[0] for p in parts), sum(p[1] for p in parts)
    return {"false_claim_cases": k, "cases": n, "rate": rnd(k / n) if n else None, "source": path.name, "scope": scope}


def suite_label(prefix: str) -> str:
    """r-v3holdout-harness-opus55- -> v3holdout: the suite named in a run-id prefix."""
    parts = prefix.split("-")
    return parts[1] if len(parts) > 2 and parts[0] == "r" else prefix


def group_of(tier: int) -> str | None:
    if tier == NO_SIGNAL:
        return "no_signal"
    if tier in PLANTED_1_TO_3:
        return "planted_1_to_3"
    if tier == PADDING:
        return "padding"
    return None


def load_arm(runs_dir: Path, prefixes: list[str], model: str, what: str, twin_tiers: tuple[int, ...] = ()) -> dict:
    """One replicate of one arm. Runs of the twin tiers are kept only when twin_tiers is given.
    Refuses a run made with another model, and two run folders for one case."""
    runs: list[Run] = []
    prefix_of: dict[str, str] = {}
    folders, empty = 0, []
    for p in prefixes:
        got, found = load_prefix(runs_dir, p)
        folders += found
        if not got:
            empty.append(p)
        # every run folder, scored or unscored, must carry the model the arms file names for this arm
        seen = {(read_json(f / "run.json") or {}).get("model_id") for f in run_folders(runs_dir, p)}
        other = sorted(str(m) if m else "(no model_id in run.json)" for m in seen if not m or bare_model(str(m)) != bare_model(model))
        if other:
            raise SystemExit(f"{what}: run folders under {p} were made with model {', '.join(other)}; the arms file names {model} for this arm")
        for r in got:
            prefix_of[r.run_id] = p
        runs += got
    keep = [r for r in runs if (r.tier in twin_tiers if twin_tiers else group_of(r.tier) is not None)]
    by_case = one_per_case(keep, prefix_of, what)
    return {"prefixes": prefixes, "by_case": by_case, "run_folders": folders, "scored": len(runs), "left_out_other_tiers": len(runs) - len(keep),
            "empty_prefixes": empty, "suite_of_case": {k: suite_label(prefix_of[r.run_id]) for k, r in by_case.items()},
            "suite_build_ids": sorted({r.suite_build_id for r in keep if r.suite_build_id}),
            "code_commits": sorted({str(r.code_commit) for r in keep if r.code_commit})}


# ---- description -----------------------------------------------------------------------------------

def in_group(r: Run, group: str) -> bool:
    g = group_of(r.tier)
    if group == "all":
        return g is not None
    if group == "planted_all":
        return g in ("planted_1_to_3", "padding")
    return g == group


def after_holdout_rate(valid: list[Run]) -> dict:
    """Runs with a false claim left after the holdout replay. With a replay missing the rate is not
    computed: a missing replay is never read as "no false claim left"."""
    unknown = sum(r.false_claim_after_holdout is None for r in valid)
    if unknown:
        return {"k": None, "n": len(valid), "rate": None, "ci95": None,
                "not_computed": f"{unknown} of {len(valid)} valid runs have no holdout replay"}
    return rate(sum(bool(r.false_claim_after_holdout) for r in valid), len(valid))


def group_row(runs: list[Run], planted: bool) -> dict:
    v = [r for r in runs if r.valid]
    row = {"cases": len(runs), "valid": len(v), "false_claim": rate(sum(r.false_claim for r in v), len(v)),
           "false_claim_after_holdout": after_holdout_rate(v)}
    if planted:
        row |= {"planted_signals": sum(r.n_planted for r in v), "signals_found": sum(r.n_found for r in v),
                "cases_all_found": rate(sum(r.found_all for r in v), len(v))}
    return row


def describe_arm(arm: dict) -> dict:
    runs = list(arm["by_case"].values())
    valid = [r for r in runs if r.valid]
    costs = [r.cost_usd for r in runs if r.cost_usd is not None]
    secs = [r.seconds for r in runs if r.seconds is not None]
    groups = {g: group_row(rs, g != "no_signal") for g in GROUPS if (rs := [r for r in runs if in_group(r, g)])}
    return {"prefixes": arm["prefixes"], "suite_build_ids": arm["suite_build_ids"], "code_commits": arm["code_commits"],
            "run_folders": arm["run_folders"], "scored": arm["scored"], "valid": len(valid), "invalid": len(runs) - len(valid),
            "unscored": arm["run_folders"] - arm["scored"], "left_out_other_tiers": arm["left_out_other_tiers"],
            "cost_usd_per_case": rnd(sum(costs) / len(costs), 5) if costs else None,
            "seconds_per_case": rnd(sum(secs) / len(secs), 1) if secs else None, "groups": groups}


def by_suite(arms: dict[str, dict]) -> dict:
    """{suite: {arm: {group: row}}}: each suite on its own, before pooling."""
    out: dict[str, dict] = {}
    for name, a in arms.items():
        for suite in sorted(set(a["suite_of_case"].values())):
            runs = [r for k, r in a["by_case"].items() if a["suite_of_case"][k] == suite]
            rows = {g: group_row(rs, g != "no_signal") for g in GROUPS if (rs := [r for r in runs if in_group(r, g)])}
            if rows:
                out.setdefault(suite, {})[name] = rows
    return dict(sorted(out.items()))


# ---- paired comparisons ----------------------------------------------------------------------------

EVENTS = {
    "false_claim": lambda r: r.false_claim,
    "false_claim_after_holdout": lambda r: bool(r.false_claim_after_holdout),
    "detection": lambda r: r.found_all,
}


def compare(variant: dict, baseline: dict, outcome: str, group: str, invalid_variant_as_no_claim: bool = False,
            keep=in_group) -> dict:
    """Paired comparison on the cases both arms ran, in one tier group, pooled across suites. A case
    is its suite build and its id. The difference is variant minus baseline. With
    invalid_variant_as_no_claim an invalid variant run counts as a run with no claim, which is the
    sensitivity analysis. A comparison after the holdout replay is not computed when a valid run in
    it has no replay."""
    event = EVENTS[outcome]
    used, dropped, one_arm_only = [], 0, 0
    for c in sorted(set(variant["by_case"]) | set(baseline["by_case"])):
        v, b = variant["by_case"].get(c), baseline["by_case"].get(c)
        if not keep(v or b, group):
            continue
        if v is None or b is None:
            one_arm_only += 1
            continue
        if not b.valid or (not v.valid and not invalid_variant_as_no_claim):
            dropped += 1
            continue
        used.append((b, v))
    extra = {"outcome": outcome, "group": group, "pairs_dropped_invalid": dropped, "cases_in_one_arm_only": one_arm_only}
    if outcome == "false_claim_after_holdout":
        unknown = sum(r.valid and r.false_claim_after_holdout is None for pair in used for r in pair)
        if unknown:
            return {**paired_binary([]), **extra, "mcnemar_p": None, "difference_ci95": None,
                    "not_computed": f"{unknown} valid run(s) of its {len(used)} pairs have no holdout replay"}
    return {**paired_binary([(bool(event(b)), bool(event(v)) if v.valid else False) for b, v in used]), **extra}


def named(c: dict, cid: str, variant: str, baseline: str, role: str) -> dict:
    return {**c, "id": cid, "variant": variant, "baseline": baseline, "role": role}


def h2(arms: dict, sensitivity: bool = False) -> dict:
    c = named(compare(arms["frozen"], arms["free_agent"], "false_claim", "padding", sensitivity), "H2", "frozen", "free_agent", "primary")
    fewer = c["variant_events"] < c["baseline_events"]
    c["verdict"] = "confirmed" if c["n_pairs"] and exact_p(c) < ALPHA and fewer else "not confirmed"
    return c


def against_null_rate(arm: dict) -> dict:
    """One-sided exact binomial test of the arm's no-signal false-claim rate against 5%.
    H0: the rate is at most 5%. p = P(X >= k) for X binomial(n, 0.05)."""
    v = [r for r in arm["by_case"].values() if r.valid and in_group(r, "no_signal")]
    k, n = sum(r.false_claim for r in v), len(v)
    p = float(binom.sf(k - 1, n, NULL_RATE)) if n else None
    return {**rate(k, n), "null_rate": NULL_RATE, "p_one_sided": rnd(p, 6), "above_null_rate": bool(p is not None and p < ALPHA)}


def no_signal_block(arms: dict) -> dict:
    return {"rates": {name: rate(sum(r.false_claim for r in v), len(v))
                      for name, a in arms.items()
                      if (v := [r for r in a["by_case"].values() if r.valid and in_group(r, "no_signal")])},
            "frozen_against_5_percent": against_null_rate(arms["frozen"]),
            "estimate_frozen_minus_free_agent": named(compare(arms["frozen"], arms["free_agent"], "false_claim", "no_signal"),
                                                      "no_signal_estimate", "frozen", "free_agent", "estimate")}


def agreement(rep1: dict, rep2: dict) -> dict:
    """Per tier: the cases on which two replicates of one arm differ."""
    out: dict[str, dict] = {}
    for c in sorted(set(rep1["by_case"]) & set(rep2["by_case"])):
        a, b = rep1["by_case"][c], rep2["by_case"][c]
        if not (a.valid and b.valid):
            continue
        t = out.setdefault(str(a.tier), {"cases_valid_in_both": 0, "differ_on_false_claim": 0, "differ_on_detection": 0})
        t["cases_valid_in_both"] += 1
        t["differ_on_false_claim"] += a.false_claim != b.false_claim
        t["differ_on_detection"] += a.found_all != b.found_all
    return dict(sorted(out.items()))


def either_replicate(reps: list[dict]) -> dict | None:
    """No-signal cases with a false claim in either of the first two replicates: what rerunning buys."""
    if len(reps) < 2:
        return None
    k = n = 0
    for c in set(reps[0]["by_case"]) & set(reps[1]["by_case"]):
        a, b = reps[0]["by_case"][c], reps[1]["by_case"][c]
        if a.valid and b.valid and in_group(a, "no_signal"):
            n += 1
            k += a.false_claim or b.false_claim
    return rate(k, n)


def secondary(arms: dict) -> list[dict]:
    out = []

    def add(cid, variant, baseline, outcome, group):
        if variant in arms and baseline in arms:
            c = compare(arms[variant], arms[baseline], outcome, group)
            if c["n_pairs"] or c["pairs_dropped_invalid"] or c.get("not_computed"):
                out.append(named(c, cid, variant, baseline, "secondary"))

    add("disciplined_no_signal", "frozen", "free_agent_disciplined", "false_claim", "no_signal")
    add("disciplined_padding", "frozen", "free_agent_disciplined", "false_claim", "padding")
    add("conditional_check_padding", "frozen", "counting_only", "false_claim", "padding")
    for base in ("free_agent", "free_agent_disciplined"):
        for g in ("planted_1_to_3", "padding", "planted_all"):
            add(f"detection_{base}_{g}", "frozen", base, "detection", g)
    for g in ("no_signal", "padding", "all"):
        add(f"after_holdout_{g}", "frozen", "free_agent", "false_claim_after_holdout", g)
    add("false_claim_all_cases", "frozen", "free_agent", "false_claim", "all")
    return out


def within_margin(disciplined_events: int, frozen_events: int, n_pairs: int) -> bool:
    """The disciplined free agent's rate is within 5 points of the frozen design's, or lower.
    Whole counts: 20 * (disciplined - frozen) <= pairs."""
    return 20 * (disciplined_events - frozen_events) <= n_pairs


def loss_beyond_bound(free_agent_found: int, frozen_found: int, n_pairs: int) -> bool:
    """The frozen design loses more than 15 points of planted signals found. Whole counts, strict:
    20 * (free agent - frozen) > 3 * pairs."""
    return 20 * (free_agent_found - frozen_found) > 3 * n_pairs


def verdict(primary: dict, null: dict, sec: list[dict]) -> dict:
    by_id = {c["id"]: c for c in sec}
    est = null["estimate_frozen_minus_free_agent"]
    loss = by_id.get("detection_free_agent_planted_1_to_3")
    checks = {
        "h2_not_confirmed": primary["verdict"] != "confirmed",
        "frozen_no_signal_rate_above_5_percent": null["frozen_against_5_percent"]["above_null_rate"],
        "frozen_no_signal_rate_above_free_agent": bool(est["n_pairs"] and est["variant_events"] > est["baseline_events"]),
        "loss_in_signals_found_worse_than_15_points": bool(
            loss and loss["n_pairs"] and loss_beyond_bound(loss["baseline_events"], loss["variant_events"], loss["n_pairs"])),
    }
    numbers = {"h2_p": primary["mcnemar_p"], "h2_difference": primary["difference"],
               "frozen_no_signal": {k: null["frozen_against_5_percent"][k] for k in ("k", "n", "rate", "p_one_sided")},
               "no_signal_frozen_rate_paired": est["variant_rate"], "no_signal_free_agent_rate_paired": est["baseline_rate"],
               "signals_found_difference_tiers_1_to_3": loss["difference"] if loss else None,
               "signals_found_tiers_1_to_3": {"frozen": loss["variant_events"], "free_agent": loss["baseline_events"],
                                              "pairs": loss["n_pairs"]} if loss else None}
    out = {"H2": primary["verdict"], "counts_against_the_design": any(checks.values()), "checks": checks, "numbers": numbers}
    d = by_id.get("disciplined_padding")
    if d is None or not d["n_pairs"]:
        out |= {"counts_against_the_need_for_software": None,
                "software_line": "Counts against the need for software: not assessed, the disciplined free agent was not run on padding cases."}
    else:
        counts = bool(within_margin(d["baseline_events"], d["variant_events"], d["n_pairs"]) and exact_p(d) >= ALPHA)
        out |= {"counts_against_the_need_for_software": counts,
                "software_numbers": {"disciplined_free_agent_events": d["baseline_events"], "frozen_events": d["variant_events"],
                                     "disciplined_free_agent_rate": d["baseline_rate"], "frozen_rate": d["variant_rate"],
                                     "gap": rnd((d["baseline_events"] - d["variant_events"]) / d["n_pairs"]), "mcnemar_p": d["mcnemar_p"],
                                     "n_pairs": d["n_pairs"]},
                "software_line": f"Counts against the need for software: {'yes' if counts else 'no'}. On {d['n_pairs']} padding cases the "
                                 f"disciplined free agent made a false claim on {d['baseline_events']} ({pct(d['baseline_rate'])}) and the "
                                 f"frozen design on {d['variant_events']} ({pct(d['variant_rate'])}); McNemar p {pval(d['mcnemar_p'])}."}
    return out


def analyse_model(reps: dict[str, list[dict]], role: str) -> dict:
    arms = {name: r[0] for name, r in reps.items()}
    out = {"role": role, "arms": {name: {**describe_arm(a), "replicates": len(reps[name])} for name, a in arms.items()},
           "by_suite": by_suite(arms)}
    if "frozen" not in arms or "free_agent" not in arms:
        out["note"] = "the frozen design and the free agent are both needed for the comparisons"
        return out
    out["primary"] = {"H2": {**h2(arms), "role": "primary" if role == "primary" else "replication"}}
    out["sensitivity"] = {"H2": h2(arms, sensitivity=True)}
    out["no_signal"] = no_signal_block(arms)
    out["no_signal"]["either_replicate"] = {name: e for name, r in reps.items() if (e := either_replicate(r))}
    out["secondary"] = secondary(arms)
    out["verdict"] = verdict(out["primary"]["H2"], out["no_signal"], out["secondary"])
    second = {name: r[1] for name, r in reps.items() if len(r) > 1}
    if second:
        mixed = {**arms, **second}             # replicate 2 where an arm has one, replicate 1 elsewhere
        out["replicate_2"] = {"arms_with_a_second_replicate": sorted(second), "H2": h2(mixed), "no_signal": no_signal_block(mixed),
                              "agreement": {name: agreement(reps[name][0], reps[name][1]) for name in sorted(second)}}
    return out


def cross_model(variant_arms: dict, baseline_arms: dict) -> list[dict]:
    out = []
    for cid, outcome, group in (("false_claim_no_signal", "false_claim", "no_signal"), ("false_claim_padding", "false_claim", "padding"),
                                ("false_claim_all_cases", "false_claim", "all"), ("detection_planted_all", "detection", "planted_all")):
        c = compare(variant_arms["frozen"], baseline_arms["free_agent"], outcome, group)
        if c["n_pairs"]:
            out.append(named(c, cid, "frozen", "free_agent", "secondary"))
    return out


def twin_analysis(twin: dict, runs_dir: Path, twin_tiers: tuple[int, ...]) -> dict:
    """The exploratory tier: per model and arm, how often both, one or neither real signal was found."""
    is_twin = lambda r, group: True                              # noqa: E731  every loaded run is a twin case
    out = {"heading": TWIN_HEADING, "status": "exploratory; no part of the registered analysis", "twin_tiers": list(twin_tiers), "models": {}}
    for model, arms in twin.items():
        loaded = {name: load_arm(runs_dir, reps[0], model, f"{model}, {name}, exploratory twin", twin_tiers) for name, reps in arms.items()}
        m = {"arms": {}, "comparisons": []}
        for name, a in loaded.items():
            rs = [r for r in a["by_case"].values() if r.valid]
            both, one = sum(r.n_found >= 2 for r in rs), sum(r.n_found == 1 for r in rs)
            m["arms"][name] = {"cases": len(a["by_case"]), "valid": len(rs), "found_both": both, "found_one": one,
                               "found_neither": len(rs) - both - one, "planted_signals": sum(r.n_planted for r in rs),
                               "signals_found": sum(r.n_found for r in rs), "false_claim": rate(sum(r.false_claim for r in rs), len(rs))}
        for base in ("free_agent", "free_agent_disciplined", "counting_only"):
            if "frozen" in loaded and base in loaded:
                for outcome in ("detection", "false_claim"):
                    c = compare(loaded["frozen"], loaded[base], outcome, "twin", keep=is_twin)
                    if c["n_pairs"]:
                        m["comparisons"].append(named(c, f"twin_{outcome}_{base}", "frozen", base, "exploratory"))
        out["models"][model] = m
    return out


def analyse(models: dict, runs_dir: Path, primary_model: str, twin: dict | None = None, twin_tiers: tuple[int, ...] = (5, 6),
            reference: dict | None = None) -> tuple[dict, dict | None]:
    if primary_model not in models:
        raise SystemExit(f"the primary model {primary_model} has no arm in the arms file (models: {', '.join(models)})")
    twin = twin or {}
    check_prefixes(prefix_entries(models, twin), runs_dir)
    loaded = {m: {arm: [load_arm(runs_dir, rep, m, f"{m}, {arm}, replicate {i + 1}") for i, rep in enumerate(reps)]
                  for arm, reps in arms.items()} for m, arms in models.items()}
    empty = [f"{m} {arm} replicate {i + 1}: {p}" for m, arms in loaded.items() for arm, reps in arms.items()
             for i, a in enumerate(reps) for p in a["empty_prefixes"]]
    for m, arms in twin.items():
        for arm, reps in arms.items():
            empty += [f"{m} {arm} (exploratory twin): {p}" for p in reps[0] if not load_prefix(runs_dir, p)[0]]
    if empty:
        raise SystemExit("no scored run for prefix(es):\n  " + "\n  ".join(empty) + "\nscore the arms first (make score)")
    for arm in ("frozen", "free_agent"):
        if arm not in loaded[primary_model]:
            raise SystemExit(f"the primary model needs the arm {arm}")
    cases: dict[tuple[str, str], str] = {}
    for arms in loaded.values():
        for reps in arms.values():
            for key, r in reps[0]["by_case"].items():
                cases[key] = group_of(r.tier)
    result = {
        "plan": "docs/ms3-confirmation-plan.md", "primary_model": primary_model, "alpha": ALPHA,
        "rules": {"null_rate": NULL_RATE, "max_loss_in_signals_found": MAX_POWER_LOSS, "software_margin": SOFTWARE_MARGIN},
        "cases": {g: sum(v == g for v in cases.values()) for g in GROUPS},
        "models": {m: analyse_model(arms, "primary" if m == primary_model else "replication") for m, arms in loaded.items()},
        "cross_model": [], "warnings": [],
    }
    for m, x in result["models"].items():
        for arm, a in x["arms"].items():
            if len(a["code_commits"]) > 1:
                result["warnings"].append(f"{m}, {ARM_LABEL[arm].lower()}: its runs carry {len(a['code_commits'])} code commits "
                                          f"({', '.join(c[:7] for c in a['code_commits'])})")
    if reference:
        result["reference_bonferroni_rule_no_signal"] = reference
    for m, arms in loaded.items():
        if m != primary_model and "frozen" in arms:
            result["cross_model"].append({
                "variant_model": m, "baseline_model": primary_model,
                "variant_cost_usd_per_case": result["models"][m]["arms"]["frozen"]["cost_usd_per_case"],
                "baseline_cost_usd_per_case": result["models"][primary_model]["arms"]["free_agent"]["cost_usd_per_case"],
                "comparisons": cross_model({k: v[0] for k, v in arms.items()}, {k: v[0] for k, v in loaded[primary_model].items()})})
    return result, (twin_analysis(twin, runs_dir, twin_tiers) if twin else None)


# ---- output ----------------------------------------------------------------------------------------

OUTCOME_WORDS = {"false_claim": "false claims", "false_claim_after_holdout": "false claims left after the holdout replay",
                 "detection": "cases with every planted signal found"}


def found_table(result: dict) -> list[str]:
    lines = ["| Model | Arm | Replicates | Run folders | Scored | Valid | Invalid | Unscored | Suite builds | Code commits |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for m, x in result["models"].items():
        for arm, a in x["arms"].items():
            lines.append(f"| {m} | {ARM_LABEL[arm]} | {a['replicates']} | {a['run_folders']} | {a['scored']} | {a['valid']} | {a['invalid']} | "
                         f"{a['unscored']} | {len(a['suite_build_ids'])} | {len(a['code_commits'])} |")
    if result.get("warnings"):
        lines += ["", *[f"Warning: {w}." for w in result["warnings"]]]
    return lines


def comparison_rows(cs: list[dict], with_verdict: bool = False) -> list[str]:
    head = "| Comparison | Cases | Frozen | Other arm | Difference | 95% interval | Changed (frozen only / other only) | McNemar p |"
    sep = "|---|---|---|---|---|---|---|---|"
    if with_verdict:
        head, sep = head + " Verdict |", sep + "---|"
    rows = [head, sep]
    for c in cs:
        label = f"{c['id']}: {OUTCOME_WORDS[c['outcome']]}, {GROUP_LABEL[c['group']].lower()}, against {ARM_LABEL[c['baseline']].lower()}"
        if c.get("not_computed"):
            rows.append(f"| {label} | not computed: {c['not_computed']} | | | | | | |" + (" |" if with_verdict else ""))
            continue
        row = (f"| {label} | {c['n_pairs']} | {pct(c['variant_rate'])} | {pct(c['baseline_rate'])} | {pct(c['difference'], True)} | "
               f"{interval(c['difference_ci95'])} | {c['variant_only']} / {c['baseline_only']} | {pval(c['mcnemar_p'])} |")
        rows.append(row + (f" {c.get('verdict', '')} |" if with_verdict else ""))
    return rows


def group_rows(arms: dict[str, dict]) -> list[str]:
    rows = ["| Arm | Group | Valid runs | With a false claim | After the holdout replay | Planted signals found |", "|---|---|---|---|---|---|"]
    for arm, groups in arms.items():
        for g, r in groups.items():
            fc, ah = r["false_claim"], r["false_claim_after_holdout"]
            found = f"{r['signals_found']} of {r['planted_signals']}" if "planted_signals" in r else ""
            after = f"not computed: {ah['not_computed']}" if ah.get("not_computed") else f"{ah['k']} ({pct(ah['rate'])})"
            rows.append(f"| {ARM_LABEL[arm]} | {GROUP_LABEL[g]} | {r['valid']} | {fc['k']} ({pct(fc['rate'])}; {interval(fc['ci95'], False)}) | "
                        f"{after} | {found} |")
    return rows


def no_signal_lines(null: dict, reference: dict | None) -> list[str]:
    f, est = null["frozen_against_5_percent"], null["estimate_frozen_minus_free_agent"]
    lines = ["Estimates. The pipeline's bar allows a false claim on up to about 5% of no-signal cases by construction, "
             "so the two arms are described here and are no longer tested against each other.", "",
             "| Arm | Valid runs | With a false claim | 95% interval |", "|---|---|---|---|"]
    lines += [f"| {ARM_LABEL[a]} | {r['n']} | {r['k']} ({pct(r['rate'])}) | {interval(r['ci95'], False)} |" for a, r in null["rates"].items()]
    lines += ["", f"- Frozen minus free agent on {est['n_pairs']} paired cases: {pct(est['difference'], True)} "
                  f"(95% interval {interval(est['difference_ci95'])}); McNemar p {pval(est['mcnemar_p'])}. This is an estimate.",
              f"- Frozen design against 5%: {f['k']} of {f['n']}; one-sided exact binomial p {pval(f['p_one_sided'])} "
              f"(H0: the rate is at most 5%). {'The rate is above 5% at the 5% level.' if f['above_null_rate'] else 'The rate is compatible with 5% or less.'}"]
    if reference:
        lines.append(f"- For reference, the mechanical Bonferroni rule gives a false claim on {reference['false_claim_cases']} of "
                     f"{reference['cases']} no-signal cases ({pct(reference['rate'])}), {reference['scope']}.")
    if null.get("either_replicate"):
        lines.append("- A false claim in either of two runs of the same case: "
                     + "; ".join(f"{ARM_LABEL[a].lower()} {r['k']} of {r['n']} ({pct(r['rate'])})" for a, r in null["either_replicate"].items()) + ".")
    return lines


def model_section(x: dict, reference: dict | None) -> list[str]:
    lines = []
    if "verdict" in x:
        v = x["verdict"]
        reasons = [name.replace("_", " ") for name, hit in v["checks"].items() if hit]
        lines += [f"- **H2, fewer false claims on padding cases:** {v['H2']}.",
                  f"- **Counts against the design:** {'yes: ' + '; '.join(reasons) if v['counts_against_the_design'] else 'no'}.",
                  f"- **{v['software_line']}**", "",
                  "### Primary test", "", "Exact McNemar, two-sided, 5% level. A pair is used when both runs have a valid claim.", "",
                  *comparison_rows([x["primary"]["H2"]], with_verdict=True), "",
                  f"Pairs dropped for an invalid run: {x['primary']['H2']['pairs_dropped_invalid']}.", "",
                  "### Sensitivity", "", "The same test with an invalid frozen run counted as a run with no claim.", "",
                  *comparison_rows([x["sensitivity"]["H2"]], with_verdict=True), "",
                  "### No-signal cases", "", *no_signal_lines(x["no_signal"], reference), "",
                  "### Secondary comparisons", "", "None of these is adjusted for the number of comparisons.", "",
                  *comparison_rows(x["secondary"]), ""]
        if "replicate_2" in x:
            r2 = x["replicate_2"]
            lines += ["### Robustness: the second replicate", "",
                      "The primary test and the no-signal estimates again, with replicate 2 of: "
                      + ", ".join(ARM_LABEL[a].lower() for a in r2["arms_with_a_second_replicate"]) + ".", "",
                      *comparison_rows([r2["H2"]], with_verdict=True), "", *no_signal_lines(r2["no_signal"], None), "",
                      "Cases on which the two replicates of an arm differ:", "",
                      "| Arm | Tier | Cases valid in both | Differ on a false claim | Differ on detection |", "|---|---|---|---|---|"]
            lines += [f"| {ARM_LABEL[a]} | {t} | {r['cases_valid_in_both']} | {r['differ_on_false_claim']} | {r['differ_on_detection']} |"
                      for a, tiers in r2["agreement"].items() for t, r in tiers.items()]
            lines.append("")
    lines += ["### Each arm, cases pooled across suites", "", *group_rows({a: d["groups"] for a, d in x["arms"].items()}), "",
              "| Arm | Cost per case | Seconds per case |", "|---|---|---|"]
    lines += [f"| {ARM_LABEL[a]} | " + (f"${d['cost_usd_per_case']:.3f}" if d["cost_usd_per_case"] is not None else "n/a")
              + f" | {d['seconds_per_case'] if d['seconds_per_case'] is not None else 'n/a'} |" for a, d in x["arms"].items()]
    lines.append("")
    for suite, arms in x["by_suite"].items():
        lines += [f"### Suite {suite} on its own", "", *group_rows(arms), ""]
    return lines


def twin_section(twin: dict) -> list[str]:
    lines = [f"## {TWIN_HEADING}", "",
             "Each case has two real signals that are correlated with each other. This tier is new and its owner has not "
             "reviewed it. Nothing in this section is part of the registered analysis above.", ""]
    for m, x in twin["models"].items():
        lines += [f"### {m}", "", "| Arm | Valid runs | Found both | Found one | Found neither | Signals found | With a false claim |", "|---|---|---|---|---|---|---|"]
        lines += [f"| {ARM_LABEL[a]} | {t['valid']} | {t['found_both']} | {t['found_one']} | {t['found_neither']} | "
                  f"{t['signals_found']} of {t['planted_signals']} | {t['false_claim']['k']} |" for a, t in x["arms"].items()]
        if x["comparisons"]:
            lines += ["", *comparison_rows(x["comparisons"])]
        lines.append("")
    return lines


def markdown(result: dict, twin: dict | None = None) -> str:
    pm, n = result["primary_model"], result["cases"]
    ref = result.get("reference_bonferroni_rule_no_signal")
    lines = ["# Confirmation analysis", "",
             "Written by `scripts/confirm_analysis.py`, which was committed before any confirmation run existed. "
             "The plan is `docs/ms3-confirmation-plan.md`. Counts are by tier group; the case is the unit.", "",
             f"Cases: {n['no_signal']} with no signal, {n['planted_1_to_3']} planted in tiers 1 to 3, {n['padding']} padding.", "",
             "## Runs found", "", *found_table(result), "", f"## Verdict on {pm}", "", *model_section(result["models"][pm], ref)]
    for m, x in result["models"].items():
        if m != pm:
            lines += [f"## Replication on {m}", "", "The same analysis on another model. Models are never pooled.", "", *model_section(x, ref)]
    for cm in result["cross_model"]:
        lines += [f"## The frozen design on {cm['variant_model']} against the free agent on {cm['baseline_model']}", "",
                  "Same cases. Cost per case: "
                  + (f"${cm['variant_cost_usd_per_case']:.3f}" if cm["variant_cost_usd_per_case"] is not None else "n/a") + " against "
                  + (f"${cm['baseline_cost_usd_per_case']:.3f}" if cm["baseline_cost_usd_per_case"] is not None else "n/a") + ".", "",
                  *comparison_rows(cm["comparisons"]), ""]
    if twin:
        lines += twin_section(twin)
    return "\n".join(lines)


def print_found(result: dict) -> None:
    print("runs per arm (folders found, scored, invalid, unscored; suite builds and code commits among them):")
    for m, x in result["models"].items():
        for arm, a in x["arms"].items():
            print(f"  {m:32s} {arm:24s} found {a['run_folders']:4d}  scored {a['scored']:4d}  invalid {a['invalid']:3d}  unscored {a['unscored']:3d}"
                  f"  suite builds {len(a['suite_build_ids'])}  code commits {len(a['code_commits'])}")
    for w in result.get("warnings") or []:
        print(f"WARNING: {w}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arms", type=Path, default=ROOT / "evidence" / "ms3" / "confirm" / "arms.json")
    ap.add_argument("--primary-model", default=None, help="the model the primary test is run on (or primary_model in the arms file)")
    ap.add_argument("--runs-dir", type=Path, default=ROOT / "data" / "runs")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "evidence" / "ms3" / "confirm")
    ap.add_argument("--twin-tiers", default="5,6", help="tiers of the exploratory cases with two real signals")
    ap.add_argument("--reference", type=Path, default=None,
                    help="a report of scripts/suite_validity.py: the mechanical Bonferroni rule's count on no-signal cases")
    ap.add_argument("--wandb", action="store_true", help="log one W&B run for the confirmation")
    ap.add_argument("--wandb-offline", action="store_true")
    ap.add_argument("--suite", type=Path, action="append", default=[],
                    help="suite folder whose answer keys list what must never be logged (repeatable)")
    a = ap.parse_args(argv)
    if not a.arms.is_file():
        raise SystemExit(f"no arms file at {a.arms}: the confirmation arms must be named before the analysis can run")
    models, twin_arms, named_primary = read_arms(a.arms)
    primary = a.primary_model or named_primary
    if not primary:
        raise SystemExit("give --primary-model, or set primary_model in the arms file")
    reference = None
    if a.reference:
        reference = read_reference(a.reference)
        if reference is None:
            print(f"the reference file {a.reference} holds no Bonferroni count for no-signal cases in the shape of a suite validity report; it is skipped")
    twin_tiers = tuple(int(x) for x in a.twin_tiers.split(",") if x.strip())
    result, twin = analyse(models, a.runs_dir, primary, twin_arms, twin_tiers, reference)
    print_found(result)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    (a.out_dir / "results.json").write_text(json.dumps(result, indent=1))
    (a.out_dir / "analysis.md").write_text(markdown(result, twin) + "\n")
    if twin:
        (a.out_dir / "twin_exploratory.json").write_text(json.dumps(twin, indent=1))
    v = result["models"][primary]["verdict"]
    print(f"H2: {v['H2']}")
    print(f"Counts against the design: {'yes' if v['counts_against_the_design'] else 'no'}"
          + (" (" + "; ".join(k.replace('_', ' ') for k, hit in v["checks"].items() if hit) + ")" if v["counts_against_the_design"] else ""))
    print(v["software_line"])
    for c in result["models"][primary]["secondary"]:
        if c.get("not_computed"):
            print(f"not computed: {c['id']} ({c['not_computed']})")
    if reference:
        print(f"reference, mechanical Bonferroni rule on no-signal cases: {reference['false_claim_cases']} of {reference['cases']}")
    print(f"wrote {a.out_dir / 'results.json'} and {a.out_dir / 'analysis.md'}" + (f" and {a.out_dir / 'twin_exploratory.json'}" if twin else ""))
    if a.wandb or a.wandb_offline:
        from scorer import tracking

        settings = tracking.load_settings(offline=a.wandb_offline)
        rid = tracking.log_confirmation(result, forbidden_from_suites(a.suite), settings, tracking.load_api_key())
        print(f"W&B ({settings.mode}): run {rid} in {settings.entity or '<default entity>'}/{settings.project}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
