#!/usr/bin/env python3
"""Join the settings sweep's design with what each variant scored, one row per variant.

The sweep ("screen") ran the pipeline on the practice suite (v3_dev, 60 cases) under 32 settings
variants for Haiku 5.5: a half-and-half design over seven two-level settings. A few more pipeline
variants were run by hand for each model. This script reads, for every variant, the settings it ran
with (the design for the 32 screen arms, checked against what the runs recorded; the run records
for the others) and its scored outcomes, and writes one small file that the console's sweep chart
and the W&B upload both read:

    python3 scripts/build_sweep_data.py            # writes src/api/api/static/data/sweep.json
    python3 scripts/build_sweep_data.py --check    # exit 1 if the file on disk is out of date

Only counts per variant leave this script: no case id, no variable name. It refuses to write if
either appears in the output.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import factorial  # noqa: E402  (the design: which variant has which level of each setting)

OUT = ROOT / "src" / "api" / "api" / "static" / "data" / "sweep.json"
DESIGN = ROOT / "evidence" / "ms3" / "factorial" / "screen-design.json"
RUN_PREFIX = "r-v3dev-harness-"

# plain names for the seven settings, in the order they read best left to right, with each level in words
SETTINGS = [
    ("max_hypotheses", "Ideas allowed", {"5": "5", "10": "10"}),
    ("reasoning_effort", "Effort", {"low": "low", "medium": "medium"}),
    ("direction_rule", "Direction rule", {"pre_registered": "stated direction", "two_sided": "either direction"}),
    ("hypothesis_reason", "Reason field", {"absent": "absent", "present": "present"}),
    ("audit_wording", "Audit wording", {"doubt_on_sign": "doubt on sign", "neutral": "neutral"}),
    ("audit_view", "Audit sees", {"count": "count only", "full": "full results"}),
    ("net_of_claims", "Overlap check", {"off": "off", "on": "on"}),
]
METRICS = {
    "false_positive_rate": {"label": "False positive rate", "about": "share of nothing-to-find cases with a claim", "better": "lower"},
    "power": {"label": "Power", "about": "share of real signals found, tiers 1 to 3", "better": "higher"},
    "decoy_false_claim_rate": {"label": "False claims on decoy cases", "about": "share of decoy cases with a false claim", "better": "lower"},
}
MODEL_NAMES = {"anthropic/claude-haiku-5-5": "Haiku 5.5", "anthropic/claude-opus-5-5": "Opus 5.5"}


def recorded_settings(run: dict, params: dict) -> dict:
    """The settings a run recorded about itself. The audit wording is a prompt variant and is not among them."""
    hp = params.get("harness_params") or run.get("harness_params") or {}
    return {
        "max_hypotheses": str(hp.get("max_hypotheses")),
        "reasoning_effort": run.get("reasoning_effort"),
        "direction_rule": hp.get("direction_rule"),
        "hypothesis_reason": "present" if hp.get("hypothesis_reason") else "absent",
        "audit_view": hp.get("audit_view"),
        "net_of_claims": "on" if hp.get("net_of_claims") else "off",
    }


def read_arms(runs_dir: Path) -> dict[str, list[tuple[dict, dict, dict | None]]]:
    arms: dict[str, list] = defaultdict(list)
    for folder in sorted(runs_dir.glob(RUN_PREFIX + "*-c-*")):
        tag = folder.name[len(RUN_PREFIX):].split("-c-")[0]
        try:
            run = json.loads((folder / "run.json").read_text())
            params = json.loads((folder / "stages" / "00_params.json").read_text())
        except (OSError, ValueError):
            continue
        outcome = None
        if (folder / "outcome.json").is_file():
            try:
                outcome = json.loads((folder / "outcome.json").read_text())
            except ValueError:
                outcome = None
        arms[tag].append((run, params, outcome))
    return arms


def score(rows: list[tuple[dict, dict, dict | None]]) -> dict:
    """Counts for one variant. A run with no valid answer is left out of the rates and counted as invalid."""
    c = {"nothing_k": 0, "nothing_n": 0, "found_k": 0, "found_n": 0, "decoy_k": 0, "decoy_n": 0, "any_false_k": 0, "valid": 0, "invalid": 0}
    cost = 0.0
    for run, _params, out in rows:
        cost += float((run.get("usage") or {}).get("cost_usd") or 0.0)
        if out is None or out.get("valid_claim") is False:
            c["invalid"] += 1
            continue
        c["valid"] += 1
        tier, false = out.get("tier"), int(out.get("false_claims") or 0) > 0
        c["any_false_k"] += false
        if tier == 0:
            c["nothing_n"] += 1
            c["nothing_k"] += false
        elif tier in (1, 2, 3):
            planted = sum(1 for v in out.get("per_candidate") or [] if v.get("planted"))
            c["found_n"] += planted
            c["found_k"] += int(out.get("detections") or 0)
        elif tier == 4:
            c["decoy_n"] += 1
            c["decoy_k"] += false
    rate = lambda k, n: round(k / n, 4) if n else None  # noqa: E731
    return {"runs": len(rows), "counts": c, "cost_per_run": round(cost / len(rows), 4) if rows else None,
            "false_positive_rate": rate(c["nothing_k"], c["nothing_n"]), "power": rate(c["found_k"], c["found_n"]),
            "decoy_false_claim_rate": rate(c["decoy_k"], c["decoy_n"]), "false_claim_rate_all_cases": rate(c["any_false_k"], c["valid"])}


def build(runs_dir: Path) -> dict:
    design = json.loads(DESIGN.read_text())
    factor_of = {f["name"]: (letter, f["levels"]) for letter, f in design["factors"].items()}
    rows = factorial.fraction32()
    planned = {}
    for i, levels in enumerate(rows, start=1):
        planned[f"screen{i:02d}"] = {name: factor_of[name][1][levels[factor_of[name][0]]] for name in factor_of}
    arms = read_arms(runs_dir)
    # the audit wording is recorded only as a prompt fingerprint: learn fingerprint -> wording from the screen arms
    wording_of: dict[str, set] = defaultdict(set)
    for tag, rws in arms.items():
        if tag in planned:
            for _run, params, _out in rws:
                wording_of[(params.get("prompts_sha"), "present" if (params.get("harness_params") or {}).get("hypothesis_reason") else "absent")].add(planned[tag]["audit_wording"])
    models: dict[str, dict] = {}
    problems = []
    for tag, rws in sorted(arms.items()):
        run0, params0, _ = rws[0]
        seen = recorded_settings(run0, params0)
        if tag in planned:
            settings = planned[tag]
            diff = {k: (settings[k], v) for k, v in seen.items() if str(settings[k]) != str(v)}
            if diff:
                problems.append(f"{tag}: the design and the run record disagree: {diff}")
            source = "design, checked against the run record"
        else:
            key = (params0.get("prompts_sha"), seen["hypothesis_reason"])
            wording = next(iter(wording_of[key])) if len(wording_of.get(key, ())) == 1 else None
            settings = seen | {"audit_wording": wording}
            source = "run record" + ("" if wording else "; audit wording not recorded")
        model = run0.get("model_id")
        entry = models.setdefault(model, {"name": MODEL_NAMES.get(model, model), "arms": []})
        entry["arms"].append({"arm": tag, "in_screen": tag in planned, "settings": settings, "settings_from": source} | score(rws))
    if problems:
        raise SystemExit("\n".join(problems))
    return {
        "about": "One row per settings variant of the pipeline on the practice suite (v3_dev, 60 cases: 20 nothing to find, "
                 "30 with one real signal, 10 with a decoy). The 32 screen arms are a half-and-half design over seven settings; "
                 "the other arms were run by hand. Exploratory: these runs did not change the registered design.",
        "suite": "v3_dev",
        "settings": [{"key": k, "label": label, "levels": [{"value": v, "label": lab} for v, lab in levels.items()]} for k, label, levels in SETTINGS],
        "metrics": METRICS,
        "models": models,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--runs", type=Path, default=ROOT / "data" / "runs")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--check", action="store_true", help="compare with the file on disk and write nothing")
    args = ap.parse_args(argv)
    data = build(args.runs)
    text = json.dumps(data, indent=1) + "\n"
    if re.search(r"c-[0-9a-f]{10}", text) or re.search(r'"V\d{1,2}"', text):
        raise SystemExit("refusing to write: a case id or a variable name is in the output")
    if args.check:
        same = args.out.is_file() and args.out.read_text() == text
        print("up to date" if same else f"{args.out} is out of date")
        return 0 if same else 1
    args.out.write_text(text)
    for model, m in data["models"].items():
        screen = sum(a["in_screen"] for a in m["arms"])
        print(f"{m['name']}: {len(m['arms'])} variants ({screen} from the screen)")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
