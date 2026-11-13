"""GET /benchmark: how each approach and model did on each set of suites, from the run folders alone.

Everything is read from runs/<run_id>/run.json and outcome.json, so the view is the same on a service
without Postgres. Suite names come from the caller (the registry, or runs/suite_versions.json).

Rules
  set        suites that are read together: New cases (v3_holdout, v3_null, v3_signal), Practice cases
             (v3_dev), Two-signal cases (v3_twin), Pilots (v1, v2). A suite with another name, or none,
             goes to "Other suites".
  kind       what was planted: nothing to find (tier 0), one real signal (tiers 1 to 3), decoy (tier 4),
             two signals (tiers 5 and 6).
  approach   free agent (level a, neutral brief), free agent with rules (level a, disciplined brief),
             pipeline (level d). Two pipeline settings are named, from harness_params in run.json:
               full            net_of_claims is true and direction_rule is "two_sided"
               counting only   net_of_claims is off and direction_rule is not "two_sided"
             These are the two settings that differ between the pipeline arms of the confirmation runs.
             Where several pipeline configurations of one model in one set share a class, the name goes
             to the configuration that also ran on New cases; the others are "settings variants", one
             row each.
  headline   the first run per case: the earliest started scored run of each case id within a row.
             Later runs of the same case are repeat runs. They are counted and summarised apart.
  rates      cases with a false claim over valid cases; real signals found over the signals planted in
             valid cases. "after" is the same count once the scorer's re-test on unseen months has
             dropped the claims that fail it; it is None when a valid case lacks the re-test.

The scan of the run folders is kept in memory for a short time (CACHE_SECONDS).
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path

from .evaluation import KEY_FIELDS, eval_id

CACHE_SECONDS = 30.0
SETS = (
    {"id": "new", "name": "New cases", "suites": ("v3_holdout", "v3_null", "v3_signal")},
    {"id": "practice", "name": "Practice cases", "suites": ("v3_dev",)},
    {"id": "twin", "name": "Two-signal cases", "suites": ("v3_twin",)},
    {"id": "pilots", "name": "Pilots", "suites": ("v1", "v2")},
    {"id": "other", "name": "Other suites", "suites": ()},
)
KINDS = (
    {"id": "nothing", "name": "Nothing to find", "tiers": (0,)},
    {"id": "one_signal", "name": "One real signal", "tiers": (1, 2, 3)},
    {"id": "decoy", "name": "Decoy", "tiers": (4,)},
    {"id": "two_signals", "name": "Two signals", "tiers": (5, 6)},
)
APPROACH_NAMES = {
    "free_agent": "Free agent", "free_agent_rules": "Free agent with rules",
    "pipeline_full": "Pipeline, full", "pipeline_counting": "Pipeline, counting only",
    "pipeline_variant": "Pipeline, settings variant",
}
APPROACH_ORDER = ("free_agent", "free_agent_rules", "free_agent_other", "pipeline_full", "pipeline_counting", "pipeline_variant", "other")
LEFT_OUT_MODELS = ("stub",)     # the baseline's stand-in model, used for smoke tests

_SET_OF_SUITE = {s: st["id"] for st in SETS for s in st["suites"]}
_KIND_OF_TIER = {t: k["id"] for k in KINDS for t in k["tiers"]}
_cache: dict[str, tuple[float, int, list[dict]]] = {}
_lock = threading.Lock()


def _read(path: Path) -> dict | None:
    try:
        obj = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def settings_class(params: dict | None) -> str:
    """full, counting or mixed, from the two pipeline settings that separate the confirmation arms."""
    p = params or {}
    overlap = p.get("net_of_claims") is True
    two_sided = p.get("direction_rule") == "two_sided"
    if overlap and two_sided:
        return "full"
    if not overlap and not two_sided:
        return "counting"
    return "mixed"


def scan(runs_dir: Path) -> list[dict]:
    """One record per run folder that has a run.json. Cached for CACHE_SECONDS, and dropped at once
    when a run folder is added or removed."""
    if not runs_dir.is_dir():
        return []
    key = str(runs_dir)
    try:
        stamp = runs_dir.stat().st_mtime_ns
    except OSError:
        stamp = 0
    now = time.monotonic()
    with _lock:
        hit = _cache.get(key)
        if hit and hit[1] == stamp and now - hit[0] < CACHE_SECONDS:
            return hit[2]
    out = []
    for p in sorted(runs_dir.iterdir()):
        run = _read(p / "run.json")
        if run is None:
            continue
        outcome = _read(p / "outcome.json")
        params = run.get("harness_params")
        if not isinstance(params, dict) and run.get("harness_level") == "d":
            params = (_read(p / "stages" / "00_params.json") or {}).get("harness_params")
        per = (outcome or {}).get("per_candidate") or []
        usage = run.get("usage") or {}
        out.append({
            "run_id": run.get("run_id") or p.name, "case_id": run.get("case_id"), "started": run.get("started"),
            "status": run.get("status"), "wall_seconds": run.get("wall_seconds"), "cost_usd": usage.get("cost_usd"),
            "key": {f: run.get(f) for f in KEY_FIELDS}, "params": params if isinstance(params, dict) else None,
            "counter_id": run.get("test_interface_run_id"),
            "scored": outcome is not None,
            "tier": outcome.get("tier") if outcome else None,
            # the same test of validity as /evaluation, so the two views agree
            "valid": bool(run.get("claim_valid")),
            "false": (outcome.get("false_claims") or 0) if outcome else 0,
            "found": (outcome.get("detections") or 0) if outcome else 0,
            "false_after": outcome.get("false_claims_after_holdout") if outcome else None,
            "found_after": outcome.get("detections_after_holdout") if outcome else None,
            "planted": sum(bool(e.get("planted")) for e in per),
        })
    with _lock:
        _cache[key] = (now, stamp, out)
    return out


def clear_cache() -> None:
    with _lock:
        _cache.clear()


def _config_id(key: dict) -> str:
    canon = "|".join(str(key.get(f) or "") for f in KEY_FIELDS if f not in ("suite_build_id", "model_id"))
    return hashlib.sha256(canon.encode()).hexdigest()[:10]


def _base_approach(key: dict, params: dict | None) -> tuple[str, str | None]:
    """(approach id before the pipeline names are settled, settings class for a pipeline)."""
    level, framing = key.get("harness_level"), key.get("brief_framing") or "neutral"
    if level == "a":
        if framing == "neutral":
            return "free_agent", None
        if framing == "disciplined":
            return "free_agent_rules", None
        return f"free_agent_other:{framing}", None
    if level == "d":
        return "pipeline", settings_class(params)
    return f"other:{level}", None


def _approach_name(aid: str) -> str:
    if aid in APPROACH_NAMES:
        return APPROACH_NAMES[aid]
    head, _, tail = aid.partition(":")
    if head == "free_agent_other":
        return f"Free agent, {tail} brief"
    if head == "pipeline_variant":
        return APPROACH_NAMES["pipeline_variant"]
    return f"Level {tail or '?'}"


def _model_rank(model_id: str | None) -> tuple:
    m = str(model_id or "")
    for i, word in enumerate(("opus", "sonnet", "haiku")):
        if word in m:
            return (i, m)
    return (9, m)


def _empty_stat() -> dict:
    return {"cases": 0, "valid": 0, "false_before": 0, "false_after": 0, "signals": 0, "found_before": 0,
            "found_after": 0, "cases_all_found": 0, "cases_all_found_after": 0, "after_known": True,
            "_cost": 0.0, "_cost_n": 0, "_sec": 0.0, "_sec_n": 0}


def _add(stat: dict, r: dict) -> None:
    stat["cases"] += 1
    if r["cost_usd"] is not None:
        stat["_cost"] += r["cost_usd"]
        stat["_cost_n"] += 1
    if r["wall_seconds"] is not None:
        stat["_sec"] += r["wall_seconds"]
        stat["_sec_n"] += 1
    if not r["valid"]:
        return
    stat["valid"] += 1
    stat["false_before"] += r["false"] > 0
    stat["signals"] += r["planted"]
    stat["found_before"] += r["found"]
    stat["cases_all_found"] += bool(r["planted"]) and r["found"] >= r["planted"]
    if r["false_after"] is None or r["found_after"] is None:
        stat["after_known"] = False
    else:
        stat["false_after"] += r["false_after"] > 0
        stat["found_after"] += r["found_after"]
        stat["cases_all_found_after"] += bool(r["planted"]) and r["found_after"] >= r["planted"]


def _finish(stat: dict) -> dict:
    out = {k: v for k, v in stat.items() if not k.startswith("_")}
    out["after_known"] = bool(out["valid"]) and out["after_known"]
    if not out["after_known"]:
        out["false_after"] = out["found_after"] = out["cases_all_found_after"] = None
    out["cost_per_run"] = round(stat["_cost"] / stat["_cost_n"], 5) if stat["_cost_n"] else None
    out["seconds_per_run"] = round(stat["_sec"] / stat["_sec_n"], 1) if stat["_sec_n"] else None
    return out


def _blocks(runs: list[dict]) -> tuple[dict, dict, dict]:
    """(by kind, by tier, all together) for a list of scored runs."""
    kinds = {k["id"]: _empty_stat() for k in KINDS}
    tiers: dict[int, dict] = {}
    total = _empty_stat()
    for r in runs:
        _add(total, r)
        _add(tiers.setdefault(r["tier"], _empty_stat()), r)
        kind = _KIND_OF_TIER.get(r["tier"])
        if kind:
            _add(kinds[kind], r)
    return ({k: _finish(v) for k, v in kinds.items() if v["cases"]},
            {str(t): _finish(v) for t, v in sorted(tiers.items(), key=lambda kv: (kv[0] is None, kv[0] or 0))},
            _finish(total))


def benchmark(runs_dir: Path, versions: dict[str, str] | None = None) -> dict:
    """versions: suite_build_id -> suite name."""
    versions = versions or {}
    records = scan(runs_dir)
    suite_runs = [r for r in records if not str(r["case_id"] or "").startswith("u-")]   # user data has no answer key
    left_out = sum(r["key"].get("model_id") in LEFT_OUT_MODELS for r in suite_runs)
    kept = [r for r in suite_runs if r["key"].get("model_id") not in LEFT_OUT_MODELS]

    # the pipeline configurations that ran on New cases keep their name everywhere
    confirmed = {r["key"].get("prompt_version") for r in kept
                 if r["key"].get("harness_level") == "d" and _SET_OF_SUITE.get(versions.get(r["key"].get("suite_build_id") or "")) == "new"}

    # (set, model) -> approach or configuration -> runs
    cells: dict[tuple, dict[tuple, list[dict]]] = {}
    for r in kept:
        suite = versions.get(r["key"].get("suite_build_id") or "")
        base, cls = _base_approach(r["key"], r["params"])
        part = (base, _config_id(r["key"]), cls) if base == "pipeline" else (base, None, None)
        cells.setdefault((_SET_OF_SUITE.get(suite, "other"), r["key"].get("model_id")), {}).setdefault(part, []).append(r | {"suite": suite})

    rows_by_set: dict[str, list[dict]] = {}
    for (set_id, model), parts in cells.items():
        named: dict[tuple, str] = {}
        for cls, aid in (("full", "pipeline_full"), ("counting", "pipeline_counting")):
            cands = [p for p in parts if p[0] == "pipeline" and p[2] == cls]
            pick = [p for p in cands if parts[p][0]["key"].get("prompt_version") in confirmed] or (cands if len(cands) == 1 else [])
            if pick:      # more than one can only be the same prompts and settings at another effort or answer format
                named[max(pick, key=lambda p: len(parts[p]))] = aid
        for part, runs in parts.items():
            base, cfg, cls = part
            aid = named.get(part) or (f"pipeline_variant:{cfg}" if base == "pipeline" else base)
            rows_by_set.setdefault(set_id, []).append(_row(set_id, model, aid, cls, runs))

    sets = []
    for st in SETS:
        rows = rows_by_set.get(st["id"], [])
        if not rows and st["id"] == "other":
            continue
        rows.sort(key=lambda r: (_model_rank(r["model_id"]), APPROACH_ORDER.index(r["approach"]["id"].split(":")[0]) if r["approach"]["id"].split(":")[0] in APPROACH_ORDER else 99,
                                 r["started"] or "", r["approach"]["id"]))
        sets.append({
            "id": st["id"], "name": st["name"], "suites": list(st["suites"]) or sorted({s for r in rows for s in r["suites"]}),
            "suites_present": sorted({s for r in rows for s in r["suites"]}),
            "models": sorted({r["model_id"] for r in rows if r["model_id"]}, key=_model_rank),
            "groups": sum(len(r["eval_ids"]) for r in rows), "runs": sum(r["runs"] for r in rows),
            "scored_runs": sum(r["scored_runs"] for r in rows), "repeat_runs": sum(r["repeat_runs"] for r in rows),
            "runs_by_model": {m: sum(r["runs"] for r in rows if r["model_id"] == m) for m in {r["model_id"] for r in rows}},
            "cost_usd": round(sum(r["cost_usd"] for r in rows), 2), "rows": rows,
        })
    return {
        "rule": "Headline counts use the first run per case: the earliest started scored run of each case within an approach and model. Later runs of the same case are repeat runs.",
        "kinds": [{"id": k["id"], "name": k["name"], "tiers": list(k["tiers"])} for k in KINDS],
        "sets": sets,
        "totals": {
            "run_folders": len(records), "suite_runs": len(kept), "scored_runs": sum(s["scored_runs"] for s in sets),
            "repeat_runs": sum(s["repeat_runs"] for s in sets), "groups": sum(s["groups"] for s in sets),
            "user_data_runs": len(records) - len(suite_runs), "left_out_runs": left_out, "left_out_models": list(LEFT_OUT_MODELS),
            "cost_usd": round(sum(s["cost_usd"] for s in sets), 2),
        },
    }


def _row(set_id: str, model: str | None, aid: str, cls: str | None, runs: list[dict]) -> dict:
    scored = sorted((r for r in runs if r["scored"]), key=lambda r: (r["started"] or "", r["run_id"]))
    first: dict[str, dict] = {}
    repeats = []
    for r in scored:
        if r["case_id"] in first:
            repeats.append(r)
        else:
            first[r["case_id"]] = r
    kinds, tiers, total = _blocks(list(first.values()))
    rep_kinds, _, rep_total = _blocks(repeats)
    # the run groups (/evaluation) that feed this row, each with its own share of the headline runs
    by_group: dict[str, list[dict]] = {}
    for r in runs:
        by_group.setdefault(eval_id(r["key"]), []).append(r)
    group_list = []
    for eid, rs in by_group.items():
        head = [r for r in rs if first.get(r["case_id"]) is r]
        g_kinds, g_tiers, g_total = _blocks(head)
        n_scored = sum(r["scored"] for r in rs)
        group_list.append({
            "eval_id": eid, "suite_version": rs[0]["suite"] or None, "suite_build_id": rs[0]["key"].get("suite_build_id"),
            "runs": len(rs), "scored_runs": n_scored, "unscored_runs": len(rs) - n_scored,
            "cases": len(head), "repeat_runs": n_scored - len(head),
            "kinds": g_kinds, "tiers": g_tiers, "all": g_total,
            "cost_usd": round(sum(r["cost_usd"] or 0 for r in rs), 2),
            "started": min((r["started"] for r in rs if r["started"]), default=None),
        })
    group_list.sort(key=lambda g: (g["suite_version"] or "", g["started"] or "", g["eval_id"]))
    key = runs[0]["key"]
    pipeline = key.get("harness_level") == "d"
    return {
        "set": set_id, "model_id": model,
        "approach": {"id": aid, "name": _approach_name(aid), "harness_level": key.get("harness_level"),
                     "brief_framing": key.get("brief_framing"), "settings_class": cls},
        # what tells one pipeline row from another; a free-agent row may pool suites with different prompts
        "config": {"reasoning_effort": key.get("reasoning_effort"), "prompt_version": key.get("prompt_version"),
                   "schema_version": key.get("schema_version"), "harness_params": runs[0]["params"]} if pipeline else None,
        "suites": sorted({r["suite"] for r in runs if r["suite"]}),
        "eval_ids": [g["eval_id"] for g in group_list], "groups": group_list,
        "runs": len(runs), "scored_runs": len(scored), "unscored_runs": len(runs) - len(scored),
        "cases": len(first), "repeat_runs": len(repeats),
        "kinds": kinds, "tiers": tiers, "all": total,
        "repeats": {"runs": len(repeats), "kinds": rep_kinds, "all": rep_total} if repeats else None,
        "cost_usd": round(sum(r["cost_usd"] or 0 for r in runs), 2),
        "cost_per_run": total["cost_per_run"], "seconds_per_run": total["seconds_per_run"],
        "started": min((r["started"] for r in runs if r["started"]), default=None),
    }
