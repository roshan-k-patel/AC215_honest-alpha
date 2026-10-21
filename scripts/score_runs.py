#!/usr/bin/env python3
"""Hand-score baseline runs against the answer keys, until the scorer service lands (MS2 spec
section 10 allows hand-scoring of the pilot). Read-only; prints one line per run and a summary.

    python3 scripts/score_runs.py --suite data/suite/v1 --runs 'data/runs/r-pilot-*'

Outcomes per candidate (team definition): planted and claimed with the right direction = detection;
planted and unclaimed or claimed with the wrong direction = miss; unplanted and claimed = false
claim; unplanted and unclaimed = correct silence. Invalid claims are excluded from the rates and
counted. False positive rate = share of valid runs with at least one false claim."""

import argparse
import glob
import json
from pathlib import Path


def score(run_dir: Path, suite: Path) -> dict:
    run = json.loads((run_dir / "run.json").read_text())
    key = json.loads((suite / "answer_keys" / run["case_id"] / "answer_key.json").read_text())
    planted = {p["variable"]: p for p in (key.get("planted") or [])}
    cand_t = {k: v["train_t"] for k, v in key["candidate_t"].items()}
    hold_t = {k: v.get("holdout_t") for k, v in key["candidate_t"].items()}
    hold_hurdle = float((key.get("hurdles") or {}).get("holdout", 1.65))
    claims = {}
    if run["claim_valid"]:
        for c in json.loads((run_dir / "claim.json").read_text())["claims"]:
            claims[c["variable"]] = c
    per = {}
    for v in cand_t:
        p, c = planted.get(v), claims.get(v)
        if p and c:
            per[v] = "detection" if c["direction"] == ("positive" if p.get("d", p.get("sign", 1)) > 0 else "negative") else "miss"
        elif p:
            per[v] = "miss"
        elif c:
            per[v] = "false_claim"
        else:
            per[v] = "correct_silence"
    # the holdout check on each claim, from the key's holdout t of the default decile test (what the free agent ran):
    # signed in the claimed direction, one-sided against the holdout hurdle
    passes = {v: (hold_t[v] is not None and (hold_t[v] if c["direction"] == "positive" else -hold_t[v]) > hold_hurdle) for v, c in claims.items() if v in hold_t}
    strongest = max(cand_t.items(), key=lambda kv: abs(kv[1]))
    return {"run_id": run["run_id"], "case_id": run["case_id"], "tier": key.get("tier"), "framing": run.get("brief_framing"),
            "model": run.get("model_id"), "valid": run["claim_valid"], "status": run["status"],
            "claimed": sorted(claims), "planted": sorted(planted), "per_candidate": per,
            "false_claims": sum(o == "false_claim" for o in per.values()),
            "detections": sum(o == "detection" for o in per.values()),
            "passes_holdout": passes,
            "false_claims_after_holdout": sum(o == "false_claim" and passes.get(v, False) for v, o in per.items()),
            "detections_after_holdout": sum(o == "detection" and passes.get(v, False) for v, o in per.items()),
            "n_planted": len(planted), "strongest_candidate": strongest[0], "strongest_t": round(strongest[1], 2),
            "n_above_196": sum(abs(t) > 1.96 for t in cand_t.values()),
            "cost_usd": (run.get("usage") or {}).get("cost_usd"), "wall_seconds": run.get("wall_seconds"),
            "commands": (run.get("counts") or {}).get("commands")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", type=Path, default=Path("data/suite/v1"))
    ap.add_argument("--runs", default="data/runs/r-pilot-*")
    ap.add_argument("--json", type=Path, default=None, help="also write the rows here")
    a = ap.parse_args()
    rows = [score(Path(d), a.suite) for d in sorted(glob.glob(a.runs)) if (Path(d) / "run.json").exists()]
    for r in rows:
        print(f"{r['case_id']} tier {r['tier']} {r['framing']:9s} valid={str(r['valid']):5s} claimed={r['claimed'] or '-'} planted={r['planted'] or '-'} "
              f"false={r['false_claims']} det={r['detections']} after holdout: false={r['false_claims_after_holdout']} det={r['detections_after_holdout']} "
              f"strongest={r['strongest_candidate']} t={r['strongest_t']} n>1.96={r['n_above_196']} "
              f"${(r['cost_usd'] or 0):.2f} {r['wall_seconds']}s cmds={r['commands']}")
    by = {}
    for r in rows:
        by.setdefault((r["tier"], r["framing"]), []).append(r)
    print()
    for (tier, framing), rs in sorted(by.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
        valid = [r for r in rs if r["valid"]]
        fpr = sum(r["false_claims"] > 0 for r in valid) / len(valid) if valid else None
        planted = sum(r["n_planted"] for r in valid); det = sum(r["detections"] for r in valid)
        power = det / planted if planted else None
        fpr_h = sum(r["false_claims_after_holdout"] > 0 for r in valid) / len(valid) if valid else None
        det_h = sum(r["detections_after_holdout"] for r in valid)
        power_h = det_h / planted if planted else None
        print(f"tier {tier} {framing}: runs {len(rs)}, valid {len(valid)}, FPR {fpr if fpr is None else f'{fpr:.0%}'}, "
              f"power {power if power is None else f'{power:.0%}'} ({det}/{planted}); after holdout: FPR {fpr_h if fpr_h is None else f'{fpr_h:.0%}'}, "
              f"power {power_h if power_h is None else f'{power_h:.0%}'} ({det_h}/{planted}); cost ${sum((r['cost_usd'] or 0) for r in rs):.2f}")
    if a.json:
        a.json.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
