#!/usr/bin/env python3
"""Replay of the frozen-design runs with a flat bar of 1.96 in place of the rising bar. Exploratory.

    python3 scripts/flat_bar_replay.py opfrozen hkfrozen [--json evidence/ms3/replay/flat_bar.json]

The arguments are the run-id tags of pipeline arms on the fresh suites. For each run the script reads
its saved test results (stages/03_results.json), its later-step decisions and its outcome.json. No
model call and no new test.

    as_run             the run's own outcome.json
    flat_later_kept    every tested variable with |t| >= 1.96 is claimed, minus the variables the run's
                       own later steps removed (audit reject, stress check, overlap check). Results
                       between 1.96 and the run's bar never reached those steps, so they are admitted
                       unchecked: an upper bound on false claims for a pipeline that kept those steps
    flat_only          every tested variable with |t| >= 1.96 is claimed, nothing else

Tier-level counts only.
"""
from __future__ import annotations

import argparse, collections, glob, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GROUP = {0: "no_signal", 1: "planted_1_to_3", 2: "planted_1_to_3", 3: "planted_1_to_3", 4: "padding"}
RULES = ("as_run", "flat_later_kept", "flat_only")
FLAT_BAR = 1.96


def replay(tag: str, runs_dir: Path) -> dict:
    counts = {r: collections.Counter() for r in RULES}
    n = collections.Counter()
    between, model = 0, None
    for d in sorted(glob.glob(str(runs_dir / f"r-v3*-harness-{tag}-c-*"))):
        if "v3dev" in d or "v3twin" in d:
            continue
        o = json.load(open(d + "/outcome.json"))
        if not o.get("valid_claim") or o["tier"] not in GROUP:
            continue
        model = model or json.load(open(d + "/run.json")).get("model_id")
        g = GROUP[o["tier"]]
        n[g] += 1
        planted = {c["variable"] for c in o["per_candidate"] if c["planted"]}
        s3 = json.load(open(d + "/stages/03_results.json"))
        t = {x["variable"]: abs(x["t_stat"]) for r in s3["results"] for x in (r.get("result") or {}).get("results") or []}
        flat = {v for v, a in t.items() if a >= FLAT_BAR}
        between += sum(FLAT_BAR <= a < s3["hurdle"] for a in t.values())
        removed = set(json.load(open(d + "/stages/04_audit.json")).get("rejected") or [])
        removed |= {x["variable"] for x in json.load(open(d + "/stages/05_robustness.json")).get("decisions") or []
                    if x.get("survives_robustness") is False}
        removed |= {x["variable"] for x in json.load(open(d + "/stages/06_conditional.json")).get("decisions") or []
                    if x.get("survives_conditional") is False}
        actual = {c["variable"] for c in o["per_candidate"] if c["claimed"]}
        for rule, claims in (("as_run", actual), ("flat_later_kept", flat - removed), ("flat_only", flat)):
            counts[rule][g, "false_claim"] += bool(claims - planted)
            if planted:
                counts[rule][g, "found"] += planted <= claims
    return {"tag": tag, "model": model, "flat_bar": FLAT_BAR, "cases": dict(n), "results_between_flat_bar_and_run_bar": between,
            "rules": {rule: {g: {"cases": n[g], "false_claim": counts[rule][g, "false_claim"],
                                 **({"found": counts[rule][g, "found"]} if g != "no_signal" else {})} for g in n}
                      for rule in RULES}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tags", nargs="+", help="run-id tags of pipeline arms, e.g. opfrozen hkfrozen")
    ap.add_argument("--runs-dir", type=Path, default=ROOT / "data" / "runs")
    ap.add_argument("--json", type=Path, default=None)
    a = ap.parse_args(argv)
    out = []
    for tag in a.tags:
        r = replay(tag, a.runs_dir)
        out.append(r)
        print(f"{tag} ({r['model']}): cases {r['cases']}; tested results between {FLAT_BAR} and the run's bar: {r['results_between_flat_bar_and_run_bar']}")
        for rule in RULES:
            print(f"  {rule:16s}", "; ".join(
                f"{g}: false {x['false_claim']}" + (f", found {x['found']}" if "found" in x else "") + f" of {x['cases']}"
                for g, x in r["rules"][rule].items()))
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
