"""Runs as the API lists them. At MS2 a run is a folder data/runs/<run_id>/ written by the
baseline (run.json, claim.json). The `runs` table may hold a row for the same run_id once the
orchestrator lands; the two are merged, with the file as the source for the summary fields."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from .db import Registry
from .evaluation import KEY_FIELDS, eval_id

log = logging.getLogger("api.runs")

SUMMARY_FIELDS = ("run_id", "case_id", "harness_level", "brief_framing", "model_id", "status", "wall_seconds",
                  "claim_valid", "n_claims", "recorded_example")


def _read_json(path: Path) -> dict | None:
    try:
        obj = json.loads(path.read_text())
    except (OSError, ValueError) as e:
        log.warning("cannot read %s: %s", path, e)
        return None
    return obj if isinstance(obj, dict) else None


def run_files(runs_dir: Path, versions: dict[str, str] | None = None) -> dict[str, dict]:
    """run_id -> the summary from run.json, for every run folder that has one.
    versions: suite_build_id -> suite name, for the suite_version field."""
    out: dict[str, dict] = {}
    if not runs_dir.is_dir():
        return out
    for p in sorted(runs_dir.iterdir()):
        run = _read_json(p / "run.json")
        if run is None:
            continue
        summary = {k: run.get(k) for k in SUMMARY_FIELDS}
        summary["run_id"] = run.get("run_id") or p.name
        summary["started"] = run.get("started")
        launch = _read_json(p / "launch.json") if (p / "launch.json").exists() else None
        if launch and launch.get("process_error"):
            summary["status"] = "interrupted" if launch.get("state") == "uncertain" else "failed"
        # the scorer's verdict, once it has written outcome.json into the run folder (after the run;
        # the tier is answer-key material and appears nowhere before scoring)
        outcome = _read_json(p / "outcome.json")
        summary["scored"] = outcome is not None
        summary["tier"] = outcome.get("tier") if outcome else None
        summary["false_claims"] = outcome.get("false_claims") if outcome else None
        summary["detections"] = outcome.get("detections") if outcome else None
        # fields the second console reads (a field that is None is left off the row)
        if outcome:
            summary["false_claims_after_holdout"] = outcome.get("false_claims_after_holdout")
            summary["detections_after_holdout"] = outcome.get("detections_after_holdout")
            summary["planted"] = sum(bool(e.get("planted")) for e in outcome.get("per_candidate") or [])
        summary["suite_version"] = (versions or {}).get(run.get("suite_build_id") or "")
        if not str(run.get("case_id") or "").startswith("u-"):
            summary["eval_id"] = eval_id({f: run.get(f) for f in KEY_FIELDS})     # the run group it belongs to
        summary["counter_id"] = run.get("test_interface_run_id")                  # its record in the tests table
        summary["cost_usd"] = (run.get("usage") or {}).get("cost_usd")
        out[summary["run_id"]] = summary
    return out


def list_runs(runs_dir: Path, db: Registry, versions: dict[str, str] | None = None) -> list[dict]:
    files = run_files(runs_dir, versions)
    merged: dict[str, dict] = {}
    for row in _table_rows(db):
        merged[row["run_id"]] = {k: row.get(k) for k in SUMMARY_FIELDS} | {"started": row.get("started"), "in_table": True}
    for run_id, summary in files.items():
        counter_id = summary.get("counter_id")
        counter = merged.pop(counter_id, {}) if counter_id and counter_id != run_id else {}
        base = merged.get(run_id, counter or {"in_table": False})
        merged[run_id] = base | {k: v for k, v in summary.items() if v is not None} | {"has_files": True}
    for row in merged.values():
        row.setdefault("has_files", False)
        if not row["has_files"] and not row.get("model_id"):
            # Test-service bookkeeping creates a DB row before any application
            # run metadata exists. Its DB default is not evidence of a live job.
            row["status"] = "ledger_only"
        row.setdefault("scored", False)
        for k in ("tier", "false_claims", "detections"):
            row.setdefault(k, None)
    return sorted(merged.values(), key=lambda r: (r.get("started") or "", r["run_id"]), reverse=True)


def get_run(runs_dir: Path, db: Registry, run_id: str) -> dict | None:
    if run_id in ("", ".", "..") or "/" in run_id or "\\" in run_id:
        return None
    folder = runs_dir / run_id
    run = _read_json(folder / "run.json") if folder.is_dir() else None
    table = next((r for r in _table_rows(db) if r["run_id"] == run_id), None)
    if run is None and table is None:
        return None
    claim = _read_json(folder / "claim.json") if folder.is_dir() else None
    outcome = _read_json(folder / "outcome.json") if folder.is_dir() else None   # the scorer's verdict, once scored
    launch = _read_json(folder / "launch.json") if (folder / "launch.json").exists() else None
    if run is None and table is not None and not table.get("model_id"):
        run = {**table, "status": "ledger_only", "claim_valid": None}
    return {"run_id": run_id, "run": run, "claim": claim, "outcome": outcome, "launch": launch,
            "table": table, "tests": db.run_tests((run or {}).get("test_interface_run_id") or run_id)}


def run_counted_tests(runs_dir: Path, db: Registry, run_id: str) -> dict | None:
    """The tests a run sent through the counter, in order. A pipeline run sends them under an id of its own
    (run.json test_interface_run_id), so they are looked up under that id; any other id is looked up as it is.
    None when the id names no run folder and no test."""
    if run_id in ("", ".", "..") or "/" in run_id or "\\" in run_id:
        return None
    folder = runs_dir / run_id
    run = _read_json(folder / "run.json") if (folder / "run.json").is_file() else None
    counter = (run or {}).get("test_interface_run_id") or run_id
    tests = db.run_tests(counter)
    if run is None and not tests:
        return None
    return {"run_id": run_id, "counter_id": counter, "tests": tests}


def _table_rows(db: Registry) -> list[dict]:
    try:
        return db.list_runs()
    except Exception as e:  # noqa: BLE001  the files are still listed when the table is unreachable
        log.warning("runs table unavailable: %s", e)
        return []
