#!/usr/bin/env python3
"""Replay of the frozen-design runs with a flat bar of 1.96 in place of the rising bar. Exploratory.

    python3 scripts/flat_bar_replay.py opfrozen      # the run-id tag of a pipeline arm on the fresh suites

Reads each run's saved test results (stages/03_results.json), its later-step decisions and its outcome.json.
No model call and no new test.
A: every tested variable with |t| >= 1.96 is claimed (no later step).
B: the same, minus variables the run's own later steps removed (audit reject, stress check, overlap check).
   Variables between 1.96 and the run's bar never reached those steps, so they are admitted unchecked.
Actual: the run's own outcome.json. Tier-level counts only."""
import glob, json, collections, sys
tag = sys.argv[1]
G = {0: "no_signal", 1: "planted_1_3", 2: "planted_1_3", 3: "planted_1_3", 4: "decoy"}
res = {k: collections.Counter() for k in ("actual", "A", "B")}
n = collections.Counter(); between = 0
for d in sorted(glob.glob(f"data/runs/r-v3*-harness-{tag}-c-*")):
    if "v3dev" in d or "v3twin" in d: continue
    o = json.load(open(d + "/outcome.json"))
    if not o.get("valid_claim"): continue
    g = G[o["tier"]]; n[g] += 1
    planted = {c["variable"] for c in o["per_candidate"] if c["planted"]}
    s3 = json.load(open(d + "/stages/03_results.json"))
    t = {}
    for r in s3["results"]:
        for x in (r.get("result") or {}).get("results") or []:
            t[x["variable"]] = abs(x["t_stat"])
    flat = {v for v, a in t.items() if a >= 1.96}
    between += sum(1.96 <= a < s3["hurdle"] for a in t.values())
    removed = set()
    a4 = json.load(open(d + "/stages/04_audit.json")); removed |= set(a4.get("rejected") or [])
    a5 = json.load(open(d + "/stages/05_robustness.json"))
    removed |= {x["variable"] for x in a5.get("decisions") or [] if x.get("survives_robustness") is False}
    a6 = json.load(open(d + "/stages/06_conditional.json"))
    removed |= {x["variable"] for x in a6.get("decisions") or [] if x.get("survives_conditional") is False}
    actual = {c["variable"] for c in o["per_candidate"] if c["claimed"]}
    for name, claims in (("actual", actual), ("A", flat), ("B", flat - removed)):
        res[name][g, "false"] += bool(claims - planted)
        if planted: res[name][g, "found"] += planted <= claims
print(tag, dict(n), "| tested results between 1.96 and the run's bar:", between)
for name in ("actual", "A", "B"):
    print(f"  {name:6s}", " ".join(f"{g}: false {res[name][g,'false']}" + (f", found {res[name][g,'found']}" if g != 'no_signal' else "") + f" of {n[g]};" for g in ("no_signal", "planted_1_3", "decoy")))
