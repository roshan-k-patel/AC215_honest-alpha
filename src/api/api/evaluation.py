"""The Evaluation view (design note, screen 3): runs grouped into evaluation runs by their
comparability key, with a scorecard per tier and the per-case verdicts under it.

Everything comes from the run folders: run.json (the key fields, cost, time) and the scorer's
outcome.json (tier, false claims, detections, validity). A run without outcome.json is listed as
unscored and takes no part in the rates. Rates are point estimates; the 95% intervals and the
relative-power column are in the scorer's scorecard.json, which this view links to.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

KEY_FIELDS = ("suite_build_id", "model_id", "harness_level", "brief_framing", "reasoning_effort")
HARNESS_NAMES = {"a": "free agent (a)", "d": "pipeline (d)"}


def _read(path: Path) -> dict | None:
    try:
        obj = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def _rate(num: int, den: int) -> float | None:
    return round(num / den, 3) if den else None


def evaluation(runs_dir: Path) -> list[dict]:
    groups: dict[tuple, dict] = {}
    if not runs_dir.is_dir():
        return []
    for p in sorted(runs_dir.iterdir()):
        run = _read(p / "run.json")
        if run is None or str(run.get("case_id", "")).startswith("u-"):
            continue                                            # user datasets have no answer key
        key = tuple(run.get(f) for f in KEY_FIELDS)
        g = groups.setdefault(key, {"key": dict(zip(KEY_FIELDS, key)), "cases": [], "tiers": {}})
        g["key"]["harness"] = HARNESS_NAMES.get(run.get("harness_level"), run.get("harness_level"))
        out = _read(p / "outcome.json")
        usage = run.get("usage") or {}
        g["cases"].append({
            "run_id": run.get("run_id") or p.name, "case_id": run.get("case_id"),
            "tier": out.get("tier") if out else None, "scored": out is not None,
            "claim_valid": run.get("claim_valid"), "n_claims": run.get("n_claims"),
            "false_claims": out.get("false_claims") if out else None,
            "detections": out.get("detections") if out else None,
            "planted": sum(e.get("planted", False) for e in out.get("per_candidate", [])) if out else None,
            "verdict": _verdict(out),
            "wall_seconds": run.get("wall_seconds"), "cost_usd": usage.get("cost_usd"), "status": run.get("status"),
            "started": run.get("started"),
        })
    for g in groups.values():
        by_tier: dict[int, list[dict]] = defaultdict(list)
        for c in g["cases"]:
            if c["scored"]:
                by_tier[c["tier"]].append(c)
        for tier, cs in sorted(by_tier.items()):
            valid = [c for c in cs if c["claim_valid"]]
            planted = sum(c["planted"] or 0 for c in valid)
            det = sum(c["detections"] or 0 for c in valid)
            fp_runs = sum((c["false_claims"] or 0) > 0 for c in valid)
            g["tiers"][str(tier)] = {
                "tier": tier, "n_cases": len(cs), "n_valid": len(valid), "n_invalid": len(cs) - len(valid),
                "runs_with_false_claim": fp_runs, "false_positive_rate": _rate(fp_runs, len(valid)),
                "planted_signals": planted, "detections": det, "power": _rate(det, planted) if planted else None,
                "cost_usd": round(sum(c["cost_usd"] or 0 for c in cs), 2),
                "mean_seconds": round(sum(c["wall_seconds"] or 0 for c in cs) / len(cs)) if cs else None,
            }
        g["n_runs"] = len(g["cases"])
        g["n_unscored"] = sum(not c["scored"] for c in g["cases"])
        g["eval_id"] = eval_id(g["key"])
        g["started"] = min((c.get("started") or "" for c in g["cases"]), default="") or None
        t0 = g["tiers"].get("0")
        valid_all = [c for c in g["cases"] if c["scored"] and c["claim_valid"]]
        g["summary"] = {
            "tiers": [int(t) for t in sorted(g["tiers"], key=int)],
            "tier0_false_positive_rate": t0["false_positive_rate"] if t0 else None,
            "false_claim_rate_all_tiers": _rate(sum((c["false_claims"] or 0) > 0 for c in valid_all), len(valid_all)),
            "power_by_tier": {t: r["power"] for t, r in sorted(g["tiers"].items(), key=lambda kv: int(kv[0])) if r["power"] is not None},
            "cost_usd": round(sum(c["cost_usd"] or 0 for c in g["cases"]), 2),
        }
        g["cases"].sort(key=lambda c: (c["tier"] if c["tier"] is not None else 99, c["case_id"] or ""))
    return sorted(groups.values(), key=lambda g: (-g["n_runs"], str(g["key"])))


def _verdict(out: dict | None) -> str:
    if out is None:
        return "unscored"
    if not out.get("valid_claim", True):
        return "invalid claim"
    fc, det = out.get("false_claims", 0), out.get("detections", 0)
    planted = sum(e.get("planted", False) for e in out.get("per_candidate", []))
    parts = []
    if planted:
        parts.append("found" if det >= planted else f"missed ({det} of {planted})")
    if fc:
        parts.append(f"{fc} false claim" + ("s" if fc > 1 else ""))
    if not parts:
        parts.append("correct silence" if not planted else "found")
    return ", ".join(parts)


def eval_id(key: dict) -> str:
    """A stable id for an evaluation run: a hash of its comparability-key fields, e-<12 hex>."""
    canon = "|".join(str(key.get(f) or "") for f in KEY_FIELDS)
    return "e-" + hashlib.sha256(canon.encode()).hexdigest()[:12]


def evaluation_run(runs_dir: Path, eid: str) -> dict | None:
    return next((g for g in evaluation(runs_dir) if g["eval_id"] == eid), None)
