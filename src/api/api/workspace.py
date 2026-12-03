"""Frontend integration surface; a deployment supplies its own run launcher.

The normal API remains read/upload capable without a launcher. The MS4 stack
opts into a durable controlled-pipeline queue; the older host preview is exploratory.
"""
from __future__ import annotations

import json
from collections import deque
from pathlib import Path

from fastapi import HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .experiments import comparisons, run_stages
from .retrieval import event_text
from .runs import get_run


class StartRun(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dataset_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    request_id: str = Field(pattern=r"^[0-9a-f-]{32,36}$")


def attach_workspace(app, settings, registry, launcher=None, sample_dir: Path | None = None):
    @app.get("/capabilities")
    def capabilities():
        return {
            "write_access_required": bool(settings.write_access_token),
            "can_start_run": launcher is not None,
            "analysis_mode": getattr(launcher, "analysis_mode", "exploratory") if launcher else None,
            "demo_mode": getattr(launcher, "demo_mode", False),
            "model": getattr(launcher, "model", None),
            "sample_available": bool(sample_dir and (sample_dir / "panel.csv").is_file()),
            "start_message": getattr(launcher, "start_message", "Exploratory agent; findings are not automatically holdout-validated.") if launcher else
                             "New investigations are not enabled on this server. You can upload data and review existing results.",
        }

    @app.post("/runs", status_code=202)
    def start_run(body: StartRun):
        if launcher is None:
            raise HTTPException(503, "New investigations are not enabled on this server.")
        dataset = next((d for d in registry.list_datasets() if d["dataset_hash"] == body.dataset_hash), None)
        if dataset is None:
            raise HTTPException(404, "Dataset not found. Upload and prepare the dataset first.")
        try:
            return launcher.start(dataset, body.request_id)
        except ValueError as e:
            raise HTTPException(409, str(e)) from None

    @app.get("/sample/{name}")
    def sample(name: str):
        if name not in {"panel.csv", "dictionary.csv", "hypotheses.yaml"} or not sample_dir:
            raise HTTPException(404, "Sample file not available.")
        path = sample_dir / name
        if not path.is_file():
            raise HTTPException(404, "Sample file not available.")
        return FileResponse(path, filename=name)

    @app.get("/runs/{run_id}/activity")
    def activity(run_id: str, event: int | None = Query(None, ge=1)):
        if get_run(settings.runs_dir, registry, run_id) is None:
            raise HTTPException(404, "Investigation not found.")
        path = settings.runs_dir / run_id / "transcript.jsonl"
        events = deque(maxlen=200)
        total = unreadable = 0
        unreadable_lines = []
        start = max(1, event - 99) if event else None
        if path.is_file():
            with path.open() as stream:
                for index, line in enumerate(stream):
                    if not line.strip():
                        continue
                    try:
                        entry = json.loads(line)
                        if not isinstance(entry, dict) or not isinstance(entry.get("event"), dict):
                            raise ValueError("Malformed event")
                        kind = entry.get("kind", "Event")
                        if not isinstance(kind, str):
                            raise ValueError("Malformed kind")
                        text = event_text(kind, entry["event"])
                    except (ValueError, TypeError, AttributeError):
                        unreadable += 1
                        if len(unreadable_lines) < 20:
                            unreadable_lines.append(index + 1)
                        continue
                    total += 1
                    if start is None or start <= index + 1 < start + 200:
                        events.append({"index": index + 1, "time": entry.get("t"), "kind": kind, "text": text})
        return {"events": list(events), "total": total, "truncated": total > len(events),
                "requested_event": event, "unreadable": unreadable, "unreadable_lines": unreadable_lines}

    @app.get("/comparisons")
    def comparisons_view():
        """Paired comparisons: the scorer's ledger joined with any saved result file, one entry per pair."""
        return comparisons(settings.runs_dir)

    @app.get("/runs/{run_id}/stages")
    def stages(run_id: str):
        """The stage files a pipeline run wrote, by file name. Empty for a run with no stages folder."""
        if get_run(settings.runs_dir, registry, run_id) is None:
            raise HTTPException(404, "Investigation not found.")
        return run_stages(settings.runs_dir, run_id)

    @app.get("/runs/{run_id}/export")
    def export(run_id: str):
        result = get_run(settings.runs_dir, registry, run_id)
        if result is None:
            raise HTTPException(404, "Investigation not found.")
        from .holdout import status
        result["holdout_validation"] = status(settings, run_id)
        return JSONResponse(result, headers={"Content-Disposition": f'attachment; filename="{run_id}.json"'})

    @app.get("/runs/{run_id}/transcript")
    def transcript(run_id: str):
        if get_run(settings.runs_dir, registry, run_id) is None:
            raise HTTPException(404, "Investigation not found.")
        path = settings.runs_dir / run_id / "transcript.jsonl"
        if not path.is_file():
            raise HTTPException(404, "No transcript has been recorded yet.")
        return FileResponse(path, media_type="application/x-ndjson", filename=f"{run_id}-transcript.jsonl")
