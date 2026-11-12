"""The Test suite view (design note, screen 3): runs grouped into test suite runs by their
comparability key, with a scorecard per tier and the per-case verdicts under it.

Everything comes from the run folders: run.json (the key fields, cost, time) and the scorer's
outcome.json (tier, false claims, detections, validity). A run without outcome.json is listed as
unscored and takes no part in the rates. Rates are point estimates; the 95% intervals and the
relative-power column are in the scorer's scorecard.json, which this view links to.

Two headline numbers per test suite run:
  false positive rate   tier 0 only: share of valid cases where the agent claimed a predictor
                        although nothing was planted;
  padding               planted tiers only: share of valid cases where the agent claimed an extra,
                        unplanted variable beside the real signal.
Runs are grouped by suite build, model, harness level, brief, reasoning effort, prompt version
and schema version. Each is also given after the holdout check (scorer 0.2 replays every claim on the sealed months
and drops what fails the one-sided hurdle), when every scored case in the tier carries it.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

# prompt_version and schema_version are hashes written by the runner (the task template and the
# claim schema for the free agent), so two prompt or schema variants are two test suite runs.
KEY_FIELDS = ("suite_build_id", "model_id", "harness_level", "brief_framing", "reasoning_effort",
              "prompt_version", "schema_version")
VARIANT_FIELDS = (("prompt_version", "prompt"), ("schema_version", "schema"))
_BASE_FIELDS = tuple(f for f in KEY_FIELDS if f not in dict(VARIANT_FIELDS))
HARNESS_NAMES = {"a": "free agent (a)", "d": "pipeline (d)"}


def _read(path: Path) -> dict | None:
    try:
        obj = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def _rate(num: int, den: int) -> float | None:
    return round(num / den, 3) if den else None


def eval_id(key: dict) -> str:
    """A stable id for a test suite run: a hash of its comparability-key fields, e-<12 hex>."""
    canon = "|".join(str(key.get(f) or "") for f in KEY_FIELDS)
    return "e-" + hashlib.sha256(canon.encode()).hexdigest()[:12]


def label_for(key: dict) -> str:
    harness = HARNESS_NAMES.get(key.get("harness_level"), key.get("harness_level") or "unknown harness")
    model = key.get("model_id") or "unknown model"
    effort = f", {key['reasoning_effort']}" if key.get("reasoning_effort") else ""
    brief = f"{key['brief_framing']} brief" if key.get("brief_framing") else "no brief"
    return f"{harness} · {model}{effort} · {brief}"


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


def evaluation(runs_dir: Path, versions: dict[str, str] | None = None) -> list[dict]:
    """versions: suite_build_id -> suite_version (from the suite_versions table); None when unknown."""
    versions = versions or {}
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
        g["key"]["suite_version"] = versions.get(run.get("suite_build_id") or "")
        out = _read(p / "outcome.json")
        per = out.get("per_candidate", []) if out else []
        usage = run.get("usage") or {}
        g["cases"].append({
            "run_id": run.get("run_id") or p.name, "case_id": run.get("case_id"),
            "tier": out.get("tier") if out else None, "scored": out is not None,
            "claim_valid": run.get("claim_valid"), "n_claims": run.get("n_claims"),
            "false_claims": out.get("false_claims") if out else None,
            "detections": out.get("detections") if out else None,
            "false_claims_after_holdout": out.get("false_claims_after_holdout") if out else None,
            "detections_after_holdout": out.get("detections_after_holdout") if out else None,
            "planted": sum(e.get("planted", False) for e in out.get("per_candidate", [])) if out else None,
            "verdict": _verdict(out),
            "planted_vars": [e["variable"] for e in per if e.get("planted")],
            "claimed_vars": [{"variable": e["variable"], "planted": bool(e.get("planted")), "direction_ok": e.get("direction_ok"),
                              "passes_holdout": e.get("passes_holdout")}
                             for e in per if e.get("claimed")],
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
            replayed = bool(valid) and all(c["false_claims_after_holdout"] is not None for c in valid)
            row = {
                "tier": tier, "n_cases": len(cs), "n_valid": len(valid), "n_invalid": len(cs) - len(valid),
                "runs_with_false_claim": fp_runs, "false_positive_rate": _rate(fp_runs, len(valid)),
                "mean_false_claims": _rate(sum(c["false_claims"] or 0 for c in valid), len(valid)),
                "cost_usd": round(sum(c["cost_usd"] or 0 for c in cs), 2),
                "mean_seconds": round(sum(c["wall_seconds"] or 0 for c in cs) / len(cs)) if cs else None,
            }
            if replayed:
                fp_hold = sum((c["false_claims_after_holdout"] or 0) > 0 for c in valid)
                row.update({"runs_with_false_claim_after_holdout": fp_hold, "false_positive_rate_after_holdout": _rate(fp_hold, len(valid))})
            if planted:
                row.update({"power": _rate(det, planted), "planted_signals": planted, "detections": det})
                if replayed:
                    det_hold = sum(c["detections_after_holdout"] or 0 for c in valid)
                    row.update({"power_after_holdout": _rate(det_hold, planted), "detections_after_holdout": det_hold})
            g["tiers"][str(tier)] = row
        g["n_runs"] = len(g["cases"])
        g["n_distinct_cases"] = len({c["case_id"] for c in g["cases"]})   # a case run twice under one key counts twice in the rates
        g["n_unscored"] = sum(not c["scored"] for c in g["cases"])
        g["eval_id"] = eval_id(g["key"])
        g["label"] = label_for(g["key"])
        # groups alike in every other field are told apart by the version that differs
        base = tuple(g["key"].get(f) for f in _BASE_FIELDS)
        siblings = [o for o in groups.values() if tuple(o["key"].get(f) for f in _BASE_FIELDS) == base]
        for field, name in VARIANT_FIELDS:
            if len({o["key"].get(field) for o in siblings}) > 1:
                g["label"] += f" · {name} {g['key'].get(field) or 'not recorded'}"
        g["started"] = min((c.get("started") or "" for c in g["cases"]), default="") or None
        t0 = g["tiers"].get("0")
        planted_cases = [c for c in g["cases"] if c["scored"] and c["claim_valid"] and (c["planted"] or 0) > 0]
        planted_replayed = bool(planted_cases) and all(c["false_claims_after_holdout"] is not None for c in planted_cases)
        g["summary"] = {
            "tiers": [int(t) for t in sorted(g["tiers"], key=int)],
            "false_positive_rate": t0["false_positive_rate"] if t0 else None,
            "false_positive_rate_after_holdout": t0.get("false_positive_rate_after_holdout") if t0 else None,
            "padding_rate_planted_tiers": _rate(sum((c["false_claims"] or 0) > 0 for c in planted_cases), len(planted_cases)),
            "padding_rate_after_holdout": _rate(sum((c["false_claims_after_holdout"] or 0) > 0 for c in planted_cases), len(planted_cases)) if planted_replayed else None,
            "power_by_tier": {t: r["power"] for t, r in sorted(g["tiers"].items(), key=lambda kv: int(kv[0])) if r.get("power") is not None},
            "power_by_tier_after_holdout": {t: r["power_after_holdout"] for t, r in sorted(g["tiers"].items(), key=lambda kv: int(kv[0])) if r.get("power_after_holdout") is not None},
            "cost_usd": round(sum(c["cost_usd"] or 0 for c in g["cases"]), 2),
        }
        g["cases"].sort(key=lambda c: (c["tier"] if c["tier"] is not None else 99, c["case_id"] or ""))
    return sorted(groups.values(), key=lambda g: (g["started"] or "", g["eval_id"]), reverse=True)


def case_tiers(runs_dir: Path) -> dict[str, int]:
    """case_id -> tier, from any scored run's outcome.json (the tier is answer-key material and
    exists nowhere else the API can read; it is shown only after scoring, on this machine)."""
    out: dict[str, int] = {}
    if not runs_dir.is_dir():
        return out
    for p in runs_dir.iterdir():
        o = _read(p / "outcome.json")
        if o and o.get("case_id") and o.get("tier") is not None:
            out[o["case_id"]] = int(o["tier"])
    return out


def evaluation_run(runs_dir: Path, eid: str, versions: dict[str, str] | None = None) -> dict | None:
    return next((g for g in evaluation(runs_dir, versions) if g["eval_id"] == eid), None)
