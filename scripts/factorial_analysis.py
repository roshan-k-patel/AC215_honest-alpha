#!/usr/bin/env python3
"""Analyse a combination experiment: the effect of each setting, estimated from every arm.

Status: exploratory. The screen is run after the design is frozen, so nothing this script prints
changes the design that the confirmation tests. The first line of its output says so.

    uv run --project src/scorer --frozen python scripts/factorial_analysis.py \\
        --experiment <name> --baseline 'A=-,B=-,C=+,D=+,E=+,F=+,G=+' \\
        --out data/runs/experiments/<name>/analysis.json \\
        --public-out evidence/ms3/factorial/<name>.json [--wandb | --wandb-offline] [--suite data/suite/v3_dev]

The experiment is run by scripts/factorial.py, which writes data/runs/experiments/<name>/design.json:
one entry per arm with its `tag`, its `levels` (a map from factor letter to -1 or +1) and its
run-id `prefix` (run folders are data/runs/<prefix><case id>), the design type and, for a fraction,
the alias of each two-factor interaction. Every arm ran the same cases and each run is scored
(outcome.json beside run.json).

What is estimated. The case is the unit. For a factor and an outcome, each case gives one number:
the mean outcome over its valid runs in the arms at +, minus the mean over its valid runs in the
arms at -. The main effect is the mean of those numbers over cases. Its 95% interval comes from the
case-level numbers (a t interval, and a percentile bootstrap over cases with a fixed seed as a
check), and its p-value from the t statistic, two-sided. In a design with 2^k arms each level is
held by half the arms, so every arm contributes to every factor's estimate.

Outcomes:
    false_claim_all         the run made at least one false claim; all cases
    false_claim_no_signal   the same, cases with no planted signal (tier 0)
    false_claim_padding     the same, padding cases (tier 4)
    detection               share of the case's planted signals found; cases with a planted signal

Invalid runs (no valid claim) are left out of a case's mean for that level and counted. A case with
no valid run at one of the two levels is dropped for that factor and counted. Two-factor
interactions are estimated the same way with the product of the two columns as the contrast; they
are listed with their aliases and are exploratory. p-values are adjusted by Holm's method across
the factors, separately for each outcome.

The decision rule, fixed before any arm of the experiment was scored. For each factor:
    1. if the + level raises false_claim_all by more than 1 percentage point and the interval of
       that effect excludes zero, choose -;
    2. else if the - level does (the effect is below -1 point and its interval excludes zero),
       choose +;
    3. else if the detection effect has an interval that excludes zero, choose the level with
       more detection;
    4. else choose the baseline level given by --baseline, and say "no difference found".
The interval used by the rule is the t interval. The output prints the numbers behind each choice.

Outputs: --out (JSON for the team: effects, intervals, counts, choices, per-arm tier-level counts,
and the ids of dropped cases), --public-out (the same without any case id), and a table on stdout.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.stats import t as student_t

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analysis_common import (ROOT, NO_SIGNAL, PADDING, Run, bare_model, check_prefixes, forbidden_from_suites, holm, interval,  # noqa: E402
                             load_prefix, one_per_case, pct, pval, rnd)

# The screen is run after the design is frozen. Its choices describe what the rule would pick; they
# are not applied to the design that the confirmation tests.
STATUS = "exploratory: this does not change the frozen design"
THRESHOLD = 0.01            # one percentage point of false_claim_all
RULE_OUTCOME, DETECTION = "false_claim_all", "detection"
OUTCOMES = {
    "false_claim_all": "runs with a false claim, all cases",
    "false_claim_no_signal": "runs with a false claim, no-signal cases",
    "false_claim_padding": "runs with a false claim, padding cases",
    "detection": "share of planted signals found, planted cases",
}
RULE_TEXT = ("For each factor: (1) if the + level raises the share of runs with a false claim over all cases by more "
             "than 1 percentage point and the interval of that effect excludes zero, choose -; (2) else if the - level "
             "does, choose +; (3) else if the detection effect has an interval that excludes zero, choose the level "
             "with more detection; (4) else choose the baseline level: no difference found.")


# ---- reading the experiment ---------------------------------------------------------------------

def _level(v) -> int:
    if v in (1, "+", "+1", "1", True, "plus", "high"):
        return 1
    if v in (-1, "-", "-1", False, "minus", "low", 0, "0"):
        return -1
    raise ValueError(f"a level must be -1 or +1, got {v!r}")


def read_design(path: Path) -> dict:
    """The one place that knows the field names of design.json."""
    d = json.loads(Path(path).read_text())
    arms = [{"tag": str(a.get("tag") or a.get("name")), "prefix": str(a.get("prefix") or a["run_id_prefix"]),
             "levels": {str(k): _level(v) for k, v in (a.get("levels") or {}).items()}}
            for a in (d.get("arms") or d.get("runs") or [])]
    if not arms:
        raise SystemExit(f"{path}: no arms")
    every = sorted(arms[0]["levels"])
    for a in arms:
        if sorted(a["levels"]) != every:
            raise SystemExit(f"{path}: arm {a['tag']} has factors {sorted(a['levels'])}, expected {every}")
    # a factor held at one level in every arm is a fixed setting of the experiment: it has no effect to estimate
    fixed = {f: arms[0]["levels"][f] for f in every if len({a["levels"][f] for a in arms}) < 2}
    letters = [f for f in every if f not in fixed]
    if not letters:
        raise SystemExit(f"{path}: every factor is at one level in every arm")
    for a in arms:
        a["levels"] = {f: a["levels"][f] for f in letters}
    raw = d.get("factors") or {}
    if isinstance(raw, list):
        raw = {str(x.get("letter") or x.get("id")): x for x in raw}

    def described(f: str) -> dict:
        x = raw.get(f) or {}
        if isinstance(x, str):
            x = {"name": x}
        labels = x.get("levels") if isinstance(x.get("levels"), dict) else {}
        pick = lambda *names: next((v for v in names if v is not None), None)      # noqa: E731
        return {"name": x.get("name") or f, "minus": pick(x.get("minus"), x.get("low"), labels.get("-")),
                "plus": pick(x.get("plus"), x.get("high"), labels.get("+"))}

    report = d.get("aliases") or {}
    if isinstance(report.get("two_factor_interactions"), dict):          # the shape scripts/factorial.py writes
        report = {k: " = ".join(v) if isinstance(v, list) else v for k, v in report["two_factor_interactions"].items()}
    aliases = {"".join(ch for ch in str(k) if ch.isalpha()): v for k, v in report.items() if isinstance(v, str)}
    return {"name": str(d.get("name") or Path(path).parent.name), "design_type": str(d.get("design_type") or d.get("design") or "unknown"),
            "factors": {f: described(f) for f in letters}, "aliases": aliases, "arms": arms, "model": d.get("model"),
            "fixed": {f: {**described(f), "level": lv} for f, lv in fixed.items()}}


def parse_baseline(text: str, letters: list[str]) -> dict[str, int]:
    out = {}
    for part in filter(None, (p.strip() for p in text.split(","))):
        k, _, v = part.partition("=")
        out[k.strip()] = _level(v.strip())
    missing = [f for f in letters if f not in out]
    if missing:
        raise SystemExit(f"--baseline has no level for {', '.join(missing)}")
    return out


def load_arms(design: dict, runs_dir: Path) -> list[dict]:
    check_prefixes([(f"arm {a['tag']}", a["prefix"]) for a in design["arms"]], runs_dir)
    arms = []
    for a in design["arms"]:
        runs, found = load_prefix(runs_dir, a["prefix"])
        by_case = one_per_case(runs, {r.run_id: a["prefix"] for r in runs}, f"arm {a['tag']}")
        arms.append({**a, "by_case": by_case, "folders": found, "scored": len(runs)})
    # one experiment is one model: a second model among the arms would be read as an effect of a setting
    models = sorted({str(bare_model(r.model_id)) for a in arms for r in a["by_case"].values() if r.model_id is not None})
    wanted = bare_model(design.get("model"))
    if len(models) > 1 or (wanted and models and models != [wanted]):
        raise SystemExit(f"the arms were run with model(s) {', '.join(models)}" + (f"; the design names {wanted}" if wanted else "")
                         + ". A combination experiment uses one model.")
    return arms


# ---- estimation -----------------------------------------------------------------------------------

def case_facts(arms: list[dict]) -> dict[str, dict]:
    """tier and number of planted signals per case, from any arm's run of it."""
    facts: dict[str, dict] = {}
    for a in arms:
        for c, r in a["by_case"].items():
            f = facts.setdefault(c, {"tier": r.tier, "n_planted": 0})
            f["n_planted"] = max(f["n_planted"], r.n_planted)
    return facts


def outcome_value(outcome: str, r: Run) -> float | None:
    if outcome == DETECTION:
        return r.detection_share
    return 1.0 if r.false_claim else 0.0


def outcome_cases(outcome: str, facts: dict[str, dict]) -> list[str]:
    if outcome == "false_claim_no_signal":
        keep = lambda f: f["tier"] == NO_SIGNAL            # noqa: E731
    elif outcome == "false_claim_padding":
        keep = lambda f: f["tier"] == PADDING              # noqa: E731
    elif outcome == DETECTION:
        keep = lambda f: f["n_planted"] > 0                # noqa: E731
    else:
        keep = lambda f: True                              # noqa: E731
    return sorted(c for c, f in facts.items() if keep(f))


def case_differences(arms: list[dict], sign_of, outcome: str, cases: list[str]) -> tuple[list[float], list[str], int, int]:
    """Per case: mean outcome over valid runs at + minus mean over valid runs at -.
    Returns (differences, dropped case ids, invalid runs left out, runs missing)."""
    diffs, dropped, invalid, missing = [], [], 0, 0
    for c in cases:
        plus, minus = [], []
        for a in arms:
            r = a["by_case"].get(c)
            if r is None:
                missing += 1
                continue
            if not r.valid:
                invalid += 1
                continue
            v = outcome_value(outcome, r)
            if v is None:
                continue
            (plus if sign_of(a) > 0 else minus).append(v)
        if plus and minus:
            diffs.append(float(np.mean(plus) - np.mean(minus)))
        else:
            dropped.append(c)
    return diffs, dropped, invalid, missing


def summarise(diffs: list[float], n_boot: int, seed: int) -> dict:
    """Mean of the case-level differences with a t interval, a bootstrap interval and a two-sided p."""
    n = len(diffs)
    if n == 0:
        return {"effect": None, "ci95_t": None, "ci95_bootstrap": None, "p": None, "n_cases": 0}
    x = np.asarray(diffs, dtype=float)
    mean = float(x.mean())
    if n < 2:
        return {"effect": rnd(mean, 5), "ci95_t": None, "ci95_bootstrap": None, "p": None, "n_cases": n}
    sd = float(x.std(ddof=1))
    if sd == 0.0:
        # every case gave the same difference: the interval has no width
        ci_t, p = [mean, mean], (1.0 if mean == 0.0 else 0.0)
    else:
        se = sd / math.sqrt(n)
        h = float(student_t.ppf(0.975, n - 1)) * se
        ci_t, p = [mean - h, mean + h], float(2 * student_t.sf(abs(mean / se), n - 1))
    rng = np.random.default_rng(seed)
    boots = x[rng.integers(0, n, size=(n_boot, n))].mean(axis=1)
    ci_b = [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]
    return {"effect": rnd(mean, 5), "ci95_t": [rnd(ci_t[0], 5), rnd(ci_t[1], 5)],
            "ci95_bootstrap": [rnd(ci_b[0], 5), rnd(ci_b[1], 5)], "p": rnd(p, 6), "n_cases": n}


def estimate(arms: list[dict], sign_of, facts: dict[str, dict], n_boot: int, seed: int) -> dict:
    out = {}
    for outcome in OUTCOMES:
        cases = outcome_cases(outcome, facts)
        diffs, dropped, invalid, missing = case_differences(arms, sign_of, outcome, cases)
        out[outcome] = {**summarise(diffs, n_boot, seed), "n_cases_dropped": len(dropped),
                        "dropped_case_ids": [k[1] if isinstance(k, tuple) else k for k in dropped],
                        "invalid_runs_left_out": invalid, "runs_missing": missing}
    return out


def excludes_zero(ci: list | None) -> bool:
    return bool(ci) and ci[0] is not None and ci[1] is not None and (ci[0] > 0 or ci[1] < 0)


def decide(outcomes: dict, baseline_level: int) -> dict:
    """The decision rule (module docstring). Returns the chosen level, the branch and the numbers."""
    fc, det = outcomes[RULE_OUTCOME], outcomes[DETECTION]
    numbers = {"false_claim_all_effect": fc["effect"], "false_claim_all_ci95_t": fc["ci95_t"],
               "detection_effect": det["effect"], "detection_ci95_t": det["ci95_t"], "threshold": THRESHOLD}
    if fc["effect"] is not None and fc["effect"] > THRESHOLD and excludes_zero(fc["ci95_t"]):
        return {"chosen": -1, "branch": 1, "numbers": numbers,
                "reason": f"the + level raises false claims by {pct(fc['effect'], True)} (interval {interval(fc['ci95_t'])})"}
    if fc["effect"] is not None and fc["effect"] < -THRESHOLD and excludes_zero(fc["ci95_t"]):
        return {"chosen": 1, "branch": 2, "numbers": numbers,
                "reason": f"the - level raises false claims by {pct(-fc['effect'], True)} (interval of the + effect {interval(fc['ci95_t'])})"}
    if det["effect"] is not None and det["effect"] != 0 and excludes_zero(det["ci95_t"]):
        level = 1 if det["effect"] > 0 else -1
        return {"chosen": level, "branch": 3, "numbers": numbers,
                "reason": f"the {'+' if level > 0 else '-'} level finds more planted signals: + minus - is "
                          f"{pct(det['effect'], True)} (interval {interval(det['ci95_t'])})"}
    return {"chosen": baseline_level, "branch": 4, "numbers": numbers,
            "reason": "no difference found; the baseline level is kept"}


def arm_counts(arm: dict) -> dict:
    tiers: dict[str, dict] = {}
    for r in arm["by_case"].values():
        t = tiers.setdefault(str(r.tier), {"cases": 0, "valid": 0, "false_claim_runs": 0, "planted": 0, "detections": 0})
        t["cases"] += 1
        if r.valid:
            t["valid"] += 1
            t["false_claim_runs"] += int(r.false_claim)
            t["planted"] += r.n_planted
            t["detections"] += r.n_found
    return dict(sorted(tiers.items()))


def analyse(design: dict, runs_dir: Path, baseline: dict[str, int], n_boot: int = 2000, seed: int = 20261112) -> dict:
    arms = load_arms(design, runs_dir)
    empty = [a["tag"] for a in arms if not a["by_case"]]
    if empty:
        raise SystemExit("no scored run for arm(s): " + ", ".join(empty) + " (score the arms first: make score)")
    facts = case_facts(arms)
    letters = sorted(design["factors"])
    factors = {}
    for f in letters:
        est = estimate(arms, lambda a, f=f: a["levels"][f], facts, n_boot, seed)
        factors[f] = {**design["factors"][f], "baseline_level": baseline[f], "outcomes": est}
    for outcome in OUTCOMES:
        adj = holm({f: factors[f]["outcomes"][outcome]["p"] for f in letters})
        for f in letters:
            factors[f]["outcomes"][outcome]["p_holm"] = rnd(adj[f], 6)
    for f in letters:
        factors[f]["decision"] = decide(factors[f]["outcomes"], baseline[f])
    interactions = []
    for f, g in itertools.combinations(letters, 2):
        signs = {a["tag"]: a["levels"][f] * a["levels"][g] for a in arms}
        entry = {"factors": f + g, "alias": design["aliases"].get(f + g) or design["aliases"].get(g + f), "exploratory": True}
        if len(set(signs.values())) < 2:
            entry["outcomes"] = None           # the product is the same in every arm: it cannot be estimated
        else:
            entry["outcomes"] = estimate(arms, lambda a: signs[a["tag"]], facts, n_boot, seed)
        interactions.append(entry)
    tiers = sorted({f["tier"] for f in facts.values()})
    return {
        "status": STATUS,
        "experiment": design["name"], "design_type": design["design_type"], "n_arms": len(arms), "n_cases": len(facts),
        "cases_per_tier": {str(t): sum(f["tier"] == t for f in facts.values()) for t in tiers},
        "outcomes": OUTCOMES, "decision_rule": RULE_TEXT, "bootstrap": {"resamples": n_boot, "seed": seed},
        "factors": factors, "interactions": interactions,
        "chosen": {f: factors[f]["decision"]["chosen"] for f in letters},
        "fixed_settings": design.get("fixed") or {},
        "arms": [{"tag": a["tag"], "levels": a["levels"], "run_folders": a["folders"], "scored": a["scored"],
                  "tiers": arm_counts(a)} for a in arms],
    }


# ---- output -----------------------------------------------------------------------------------------

def public_view(result: dict) -> dict:
    """The result without any case id: what may be committed and logged."""
    def strip(x):
        if isinstance(x, dict):
            return {k: strip(v) for k, v in x.items() if k != "dropped_case_ids"}
        if isinstance(x, list):
            return [strip(v) for v in x]
        return x
    return strip(result)


def sign(level: int) -> str:
    return "+" if level > 0 else "-"


def markdown(result: dict) -> str:
    lines = [STATUS, "", f"# Combination experiment `{result['experiment']}`", "",
             f"{result['n_arms']} arms ({result['design_type']}), {result['n_cases']} cases each. "
             "An effect is the + level minus the - level, averaged over cases; intervals are 95%.", "",
             *(["Held at one level in every arm: " + "; ".join(
                 f"{f} ({x['name']}) at {x['plus'] if x['level'] > 0 else x['minus']}" for f, x in result["fixed_settings"].items()) + ".", ""]
               if result.get("fixed_settings") else []),
             "| Factor | - | + | False claims, all cases | Holm p | Planted signals found | Holm p | Chosen | Why |",
             "|---|---|---|---|---|---|---|---|---|"]
    for f, x in result["factors"].items():
        fc, det, d = x["outcomes"][RULE_OUTCOME], x["outcomes"][DETECTION], x["decision"]
        lines.append(f"| {f}: {x['name']} | {x['minus']} | {x['plus']} | {pct(fc['effect'], True)} ({interval(fc['ci95_t'])}) | "
                     f"{pval(fc['p_holm'])} | {pct(det['effect'], True)} ({interval(det['ci95_t'])}) | {pval(det['p_holm'])} | "
                     f"{sign(d['chosen'])} | rule {d['branch']}: {d['reason']} |")
    lines += ["", "| Factor | False claims, no-signal cases | False claims, padding cases | Cases dropped | Invalid runs left out |", "|---|---|---|---|---|"]
    for f, x in result["factors"].items():
        ns, pad, fc = x["outcomes"]["false_claim_no_signal"], x["outcomes"]["false_claim_padding"], x["outcomes"][RULE_OUTCOME]
        lines.append(f"| {f} | {pct(ns['effect'], True)} ({interval(ns['ci95_t'])}) | {pct(pad['effect'], True)} ({interval(pad['ci95_t'])}) | "
                     f"{fc['n_cases_dropped']} | {fc['invalid_runs_left_out']} |")
    lines += ["", "Two-factor interactions (exploratory; in a fraction each is mixed with its aliases):", "",
              "| Pair | Alias | False claims, all cases | Planted signals found |", "|---|---|---|---|"]
    for i in result["interactions"]:
        if i["outcomes"] is None:
            lines.append(f"| {i['factors']} | {i['alias'] or ''} | cannot be estimated in this design | |")
            continue
        fc, det = i["outcomes"][RULE_OUTCOME], i["outcomes"][DETECTION]
        lines.append(f"| {i['factors']} | {i['alias'] or ''} | {pct(fc['effect'], True)} ({interval(fc['ci95_t'])}) | "
                     f"{pct(det['effect'], True)} ({interval(det['ci95_t'])}) |")
    lines += ["", "Decision rule, fixed before any arm was scored: " + result["decision_rule"], "",
              "Chosen levels: " + ", ".join(f"{f}={sign(v)}" for f, v in result["chosen"].items())]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--experiment", help="name: the design is read from data/runs/experiments/<name>/design.json")
    ap.add_argument("--design-file", type=Path, help="path of a design.json (in place of --experiment)")
    ap.add_argument("--runs-dir", type=Path, default=ROOT / "data" / "runs")
    ap.add_argument("--baseline", required=True, help="the baseline level of every factor, e.g. 'A=-,B=-,C=+'")
    ap.add_argument("--out", type=Path, help="JSON for the team (holds the ids of dropped cases)")
    ap.add_argument("--public-out", type=Path, help="the same without any case id")
    ap.add_argument("--bootstrap", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261112)
    ap.add_argument("--wandb", action="store_true", help="log one W&B run for the experiment")
    ap.add_argument("--wandb-offline", action="store_true")
    ap.add_argument("--suite", type=Path, action="append", default=[],
                    help="suite folder whose answer keys list what must never be logged (repeatable)")
    a = ap.parse_args(argv)
    if not a.design_file and not a.experiment:
        ap.error("give --experiment or --design-file")
    path = a.design_file or (a.runs_dir / "experiments" / a.experiment / "design.json")
    if not path.is_file():
        raise SystemExit(f"no design file at {path}")
    design = read_design(path)
    baseline = parse_baseline(a.baseline, sorted(design["factors"]))
    result = analyse(design, a.runs_dir, baseline, a.bootstrap, a.seed)
    public = public_view(result)
    for target, body in ((a.out, result), (a.public_out, public)):
        if target:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(body, indent=1))
    print(markdown(result))
    if a.wandb or a.wandb_offline:
        from scorer import tracking

        settings = tracking.load_settings(offline=a.wandb_offline)
        rid = tracking.log_factorial(public, forbidden_from_suites(a.suite), settings, tracking.load_api_key())
        print(f"\nW&B ({settings.mode}): run {rid} in {settings.entity or '<default entity>'}/{settings.project}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
