"""scorer score --suite <suite dir> --runs '<glob>' [--db]      outcome.json per run (+ outcomes rows)
scorer scorecard --runs '<glob>' --out <file> [--wandb]         scorecards per comparability key (+ one W&B run each)
scorer compare --baseline <key id> --variant <key id> --runs '<glob>' [--wandb]
                                                                paired comparison on the cases both ran

The suite directory holds cases/, answer_keys/ and, when mounted, holdout/ (the scorer is the only
container that mounts answer_keys/, and it mounts holdout/ to replay every claim on the sealed
months). Each run directory holds run.json and claim.json from the baseline or the pipeline.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from pathlib import Path

from . import tracking
from .compare import group_by_key, paired_compare, record_comparison, resolve_key
from .db import make_sink
from .score import RunInputs, oracle_power_sums, reference_after_holdout, score_run, write_outcome
from .scorecard import build_scorecards


def _schemas(schemas_dir: Path) -> tuple[dict, dict]:
    return (json.loads((schemas_dir / "claim.schema.json").read_text()),
            json.loads((schemas_dir / "outcome.schema.json").read_text()))


def _run_dirs(pattern: str) -> list[Path]:
    return sorted(Path(p) for p in glob.glob(pattern) if (Path(p) / "run.json").exists())


def cmd_score(a) -> int:
    claim_schema, outcome_schema = _schemas(a.schemas)
    sink = make_sink(os.environ.get("DATABASE_URL") if a.db else None)
    n, invalid = 0, 0
    for rd in _run_dirs(a.runs):
        run = json.loads((rd / "run.json").read_text())
        cid = run["case_id"]
        hd = a.suite / "holdout" / cid
        inp = RunInputs(run_dir=rd, case_dir=a.suite / "cases" / cid, key_dir=a.suite / "answer_keys" / cid,
                        holdout_dir=hd if (hd / "holdout.parquet").exists() else None)
        if not (inp.key_dir / "answer_key.json").exists():
            print(f"skip {rd.name}: no answer key for {cid} (user dataset?)", file=sys.stderr)
            continue
        out = score_run(inp, claim_schema, looks_counted=run.get("looks_counted"))
        p = write_outcome(out, rd, outcome_schema)
        case_meta = json.loads((inp.case_dir / "case.json").read_text())
        rows = sink.write(out, case_meta)
        n += 1
        invalid += not out["valid_claim"]
        after = (f" after holdout: false_claims={out['false_claims_after_holdout']} detections={out['detections_after_holdout']}"
                 if out.get("false_claims_after_holdout") is not None else " (no holdout mounted)")
        print(f"{rd.name}: tier {out['tier']} valid={out['valid_claim']} false_claims={out['false_claims']} detections={out['detections']}{after} -> {p} ({rows} rows)")
    print(f"scored {n} runs, {invalid} invalid")
    return 0


def load_outcomes(runs: str, suite: Path) -> tuple[list[dict], list[dict]]:
    """Scored runs (outcome.json) with the fields the scorecard needs from run.json and the answer
    key, and the answer keys themselves (only to know what must never be logged)."""
    outs, keys = [], []
    for rd in _run_dirs(runs):
        p = rd / "outcome.json"
        if not p.exists():
            continue
        o = json.loads(p.read_text())
        run = json.loads((rd / "run.json").read_text())
        key_dir = suite / "answer_keys" / o["case_id"]
        key = json.loads((key_dir / "answer_key.json").read_text()) if (key_dir / "answer_key.json").exists() else {}
        o["_key"] = {"suite_build_id": o.get("suite_build_id"), "model_id": run.get("model_id"), "harness_level": run.get("harness_level"),
                     "brief_framing": run.get("brief_framing"), "reasoning_effort": run.get("reasoning_effort"),
                     "prompt_version": run.get("prompt_version"), "schema_version": run.get("schema_version"), "code_commit": run.get("code_commit")}
        o["_reference_p_some_above"] = (key.get("reshuffle_sims") or {}).get("p_some_abs_train_t_above_hurdle")
        o["_reference_after_holdout"] = reference_after_holdout(key) if key else None
        o.update(oracle_power_sums(key))
        o["_n_wrong_sign"] = sum(e.get("wrong_sign", False) for e in o["per_candidate"])
        o["_relatives"] = [r["variable"] for r in key.get("relatives") or []]
        outs.append(o)
        keys.append(key)
    return outs, keys


def cmd_scorecard(a) -> int:
    outs, keys = load_outcomes(a.runs, a.suite)
    cards = build_scorecards(outs)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(cards, indent=1))
    for c in cards:
        k = c["key"]
        print(f"[{c['key_id']}] {k['model_id']} level {k['harness_level']} {k['brief_framing']} build {k['suite_build_id']}: {c['n_runs']} runs")
        for tier, r in c["tiers"].items():
            fpr = r["false_positive_rate"]
            line = f"  tier {tier}: n={r['n_cases']} valid={r['n_valid']} FPR={fpr if fpr is None else f'{fpr:.0%}'} CI={r['fpr_ci95']}"
            if "power" in r:
                line += f" power={r['power']:.0%} CI={r['power_ci95']} relative={r['relative_power']}"
            if "reference_fpr_test_all_report_best" in r:
                line += f" reference(test all, report best)={r['reference_fpr_test_all_report_best']:.0%}"
            print(line)
            if "false_positive_rate_after_holdout" in r:
                after = f"    after holdout: FPR={r['false_positive_rate_after_holdout']:.0%} CI={r['fpr_after_holdout_ci95']}"
                if "power_after_holdout" in r:
                    after += f" power={r['power_after_holdout']:.0%} CI={r['power_after_holdout_ci95']} relative={r['relative_power_after_holdout']} (ceiling {r['mean_oracle_power']})"
                if "reference_fpr_after_holdout" in r:
                    after += f" reference(best, then holdout)={r['reference_fpr_after_holdout']:.0%}"
                print(after)
            if r.get("padded_runs") or "relative_claims" in r:
                print(f"    padded runs={r['padded_runs']}" + (f" relative claims={r['relative_claims']}" if "relative_claims" in r else ""))
    print(f"wrote {a.out}")
    if a.wandb or a.wandb_offline:
        by_key, _ = group_by_key(outs)
        settings = tracking.load_settings(offline=a.wandb_offline)
        ids = tracking.log_scorecards(cards, by_key, tracking.forbidden_strings(keys), settings, tracking.load_api_key())
        print(f"W&B ({settings.mode}): {len(ids)} run(s) in {settings.entity or '<default entity>'}/{settings.project}")
    return 0


def cmd_compare(a) -> int:
    outs, keys = load_outcomes(a.runs, a.suite)
    by_key, key_fields = group_by_key(outs)
    b, v = resolve_key(a.baseline, key_fields), resolve_key(a.variant, key_fields)
    if b == v:
        raise SystemExit("baseline and variant are the same comparability key")
    res = paired_compare(by_key[b], by_key[v])
    if res["n_shared_cases"] == 0:
        raise SystemExit(f"no shared cases between {b} and {v} (different suite builds?)")
    builds = sorted({str(key_fields[b]["suite_build_id"]), str(key_fields[v]["suite_build_id"])})
    n_var = record_comparison(a.ledger, b, v, builds, res["n_shared_cases"])
    res = paired_compare(by_key[b], by_key[v], n_variants=n_var)
    res.update(baseline={"key_id": b, "key": key_fields[b]}, variant={"key_id": v, "key": key_fields[v]},
               n_variants_vs_baseline=n_var, ledger=str(a.ledger))
    print(f"baseline {b} vs variant {v}: {res['n_shared_cases']} shared cases; variant #{n_var} compared against this baseline")
    for tier, metrics in res["tiers"].items():
        for metric, r in metrics.items():
            print(f"  tier {tier} {metric:14s} n={r['n_pairs']:3d} baseline={r['baseline_rate']} variant={r['variant_rate']} "
                  f"diff={r['difference']} CI={r['difference_ci95']} discordant +{r['variant_only']}/-{r['baseline_only']} "
                  f"McNemar p={r['mcnemar_p']:.4f} (Bonferroni x{n_var}: {r['mcnemar_p_bonferroni']:.4f})")
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1))
        print(f"wrote {a.out}")
    if a.wandb or a.wandb_offline:
        settings = tracking.load_settings(offline=a.wandb_offline)
        tracking.log_comparison(res, tracking.forbidden_strings(keys), settings, tracking.load_api_key())
        print(f"W&B ({settings.mode}): logged to {settings.entity or '<default entity>'}/{settings.project}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="scorer")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score", help="outcome.json per run")
    s.add_argument("--suite", type=Path, default=Path(os.environ.get("SUITE_DIR", "/suite")))
    s.add_argument("--runs", default=os.environ.get("RUNS_GLOB", "/runs/r-*"))
    s.add_argument("--schemas", type=Path, default=Path(os.environ.get("SCHEMAS_DIR", "/schemas")))
    s.add_argument("--db", action="store_true", help="also insert outcomes rows (DATABASE_URL)")
    s.set_defaults(fn=cmd_score)
    c = sub.add_parser("scorecard", help="scorecards per comparability key")
    c.add_argument("--suite", type=Path, default=Path(os.environ.get("SUITE_DIR", "/suite")))
    c.add_argument("--runs", default=os.environ.get("RUNS_GLOB", "/runs/r-*"))
    c.add_argument("--schemas", type=Path, default=Path(os.environ.get("SCHEMAS_DIR", "/schemas")))
    c.add_argument("--out", type=Path, default=Path(os.environ.get("SCORECARD_OUT", "/runs/scorecard.json")))
    c.add_argument("--wandb", action="store_true", help="log one W&B run per comparability key (settings from env)")
    c.add_argument("--wandb-offline", action="store_true", help="as --wandb, in W&B offline mode (no API key needed)")
    c.set_defaults(fn=cmd_scorecard)
    k = sub.add_parser("compare", help="paired comparison of a variant against a baseline on their shared cases")
    k.add_argument("--baseline", required=True, help="comparability key id (or unique prefix), as printed by scorecard")
    k.add_argument("--variant", required=True, help="comparability key id (or unique prefix)")
    k.add_argument("--suite", type=Path, default=Path(os.environ.get("SUITE_DIR", "/suite")))
    k.add_argument("--runs", default=os.environ.get("RUNS_GLOB", "/runs/r-*"))
    k.add_argument("--ledger", type=Path, default=Path(os.environ.get("COMPARE_LEDGER", "/runs/comparisons.jsonl")),
                   help="JSON-lines record of every comparison (counts variants tried per baseline)")
    k.add_argument("--out", type=Path, default=None, help="also write the result as JSON")
    k.add_argument("--wandb", action="store_true")
    k.add_argument("--wandb-offline", action="store_true")
    k.set_defaults(fn=cmd_compare)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
