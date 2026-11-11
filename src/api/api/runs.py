"""Runs as the API lists them. At MS2 a run is a folder data/runs/<run_id>/ written by the
baseline (run.json, claim.json). The `runs` table may hold a row for the same run_id once the
orchestrator lands; the two are merged, with the file as the source for the summary fields."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from .db import Registry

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


def run_files(runs_dir: Path) -> dict[str, dict]:
    """run_id -> the summary from run.json, for every run folder that has one."""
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
        out[summary["run_id"]] = summary
    return out


def list_runs(runs_dir: Path, db: Registry) -> list[dict]:
    files = run_files(runs_dir)
    merged: dict[str, dict] = {}
    for row in _table_rows(db):
        merged[row["run_id"]] = {k: row.get(k) for k in SUMMARY_FIELDS} | {"started": row.get("started"), "in_table": True}
    for run_id, summary in files.items():
        base = merged.get(run_id, {"in_table": False})
        merged[run_id] = base | {k: v for k, v in summary.items() if v is not None} | {"has_files": True}
    for row in merged.values():
        row.setdefault("has_files", False)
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
    return {"run_id": run_id, "run": run, "claim": claim, "outcome": outcome, "launch": launch,
            "table": table, "tests": db.run_tests(run_id)}


def _table_rows(db: Registry) -> list[dict]:
    try:
        return db.list_runs()
    except Exception as e:  # noqa: BLE001  the files are still listed when the table is unreachable
        log.warning("runs table unavailable: %s", e)
        return []
