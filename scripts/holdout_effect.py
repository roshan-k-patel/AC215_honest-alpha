#!/usr/bin/env python3
"""What the scorer's re-test on held-back months changes, for every arm: counts before and after.

    python3 scripts/holdout_effect.py [--json evidence/ms3/replay/holdout_effect.json]

Every scored run records its picks as claimed and again after the scorer re-tested each pick once on
the held-back months (2011 to 2019, a bar of 1.65 in the claimed direction) and dropped the ones that
failed. The agent never sees those months and does not know the re-test happens. This script counts,
per experiment, model, arm and kind of case:

    false_before / false_after    cases with at least one false claim, as claimed and after the re-test
    found_before / found_after    cases with every planted signal claimed, as claimed and after the re-test

The "before" counts and the false claims after the re-test are already in the registered analysis; the
script recomputes them as a check. "found_after" is new: it shows the real signals the re-test removes.
Exploratory. Tier-level counts only.
"""
from __future__ import annotations

import argparse, collections, glob, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence" / "ms3"
GROUP = {0: "no_signal", 1: "planted_1_to_3", 2: "planted_1_to_3", 3: "planted_1_to_3", 4: "padding", 5: "twin", 6: "twin"}
PRACTICE = {"baseline-opus55": "free_agent", "baseline-haiku55": "free_agent", "baseline-gpt61": "free_agent",
            "harness-opus55base": "counting_only", "harness-haiku55base": "counting_only",
            "harness-opus55final": "kept", "harness-haiku55final": "kept"}


def first_replicate(spec) -> list[str]:
    reps = spec["replicates"] if isinstance(spec, dict) else spec
    return reps[0] if reps and isinstance(reps[0], list) else reps


def arms() -> list[tuple[str, str | None, str, list[str]]]:
    """(experiment, model or None to read it from the runs, arm, run-id prefixes)."""
    out = []
    conf = json.loads((EV / "confirm" / "arms.json").read_text())
    for model, a in conf["models"].items():
        out += [("confirmation", model, arm, first_replicate(spec)) for arm, spec in a.items()]
    twin = EV / "twin" / "arms.json"
    if twin.exists():
        for model, a in (json.loads(twin.read_text()).get("exploratory_twin") or {}).items():
            out += [("twin", model, arm, first_replicate(spec)) for arm, spec in a.items()]
    out += [("practice", None, arm, [f"r-v3dev-{name}-c-"]) for name, arm in PRACTICE.items()]
    return out


def count(runs_dir: Path) -> list[dict]:
    rows = []
    for experiment, model, arm, prefixes in arms():
        c = collections.defaultdict(collections.Counter)
        seen_model = model
        for prefix in prefixes:
            for d in sorted(glob.glob(str(runs_dir / f"{prefix}*"))):
                try:
                    o = json.load(open(d + "/outcome.json"))
                except (OSError, ValueError):
                    continue
                if not o.get("valid_claim") or o.get("tier") not in GROUP:
                    continue
                if (experiment == "twin") != (o["tier"] in (5, 6)):
                    continue
                if seen_model is None:
                    seen_model = json.load(open(d + "/run.json")).get("model_id")
                g = c[GROUP[o["tier"]]]
                n_planted = sum(bool(x["planted"]) for x in o["per_candidate"])
                g["valid"] += 1
                g["false_before"] += o["false_claims"] > 0
                g["false_after"] += o["false_claims_after_holdout"] > 0
                if n_planted:
                    g["with_signal"] += 1
                    g["found_before"] += o["detections"] == n_planted
                    g["found_after"] += o["detections_after_holdout"] == n_planted
        for group, g in c.items():
            rows.append({"experiment": experiment, "model": seen_model, "arm": arm, "group": group, "valid": g["valid"],
                         "false_before": g["false_before"], "false_after": g["false_after"],
                         "found_before": g["found_before"] if g["with_signal"] else None,
                         "found_after": g["found_after"] if g["with_signal"] else None})
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-dir", type=Path, default=ROOT / "data" / "runs")
    ap.add_argument("--json", type=Path, default=None)
    a = ap.parse_args(argv)
    rows = count(a.runs_dir)
    tot = collections.defaultdict(collections.Counter)
    for r in rows:
        if r["experiment"] == "confirmation":
            t = tot[r["model"], r["arm"]]
            for k in ("valid", "false_before", "false_after"):
                t[k] += r[k]
            if r["found_before"] is not None:
                t["with_signal"] += r["valid"]; t["found_before"] += r["found_before"]; t["found_after"] += r["found_after"]
    print("confirmation, all cases: false claims before -> after; every signal found before -> after")
    for (model, arm), t in tot.items():
        print(f"  {model:28s} {arm:24s} false {t['false_before']:3d} -> {t['false_after']:3d} of {t['valid']:3d}; "
              f"found {t['found_before']:3d} -> {t['found_after']:3d} of {t['with_signal']:3d}")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(rows, indent=1))
        print(f"wrote {a.json}: {len(rows)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
