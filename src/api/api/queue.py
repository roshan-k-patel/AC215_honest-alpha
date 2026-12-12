"""Durable local queue. One worker; metadata-only inputs, no database or data mount.

Publishing is atomic. A repeated request ID always returns the original run, even
across API restarts. Interrupted jobs are never automatically replayed: tests may
already have been counted. This adapter is for the single-host MS4 stack.
"""
from __future__ import annotations

import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import shutil
import uuid


def write_json(path: Path, value: dict):
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w") as stream:
        json.dump(value, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    temp.replace(path)


class QueueLauncher:
    analysis_mode = "controlled"

    def __init__(self, settings):
        self.settings = settings
        self.demo_mode = settings.demo_mode
        self.model = "Deterministic demo (no LLM)" if self.demo_mode else settings.llm_model
        if not self.demo_mode and not self.model:
            raise ValueError("Live queue requires LLM_MODEL")
        self.start_message = (
            "Deterministic demo: fixed role responses exercise the full pipeline with real counted statistical tests."
            if self.demo_mode else "Controlled pipeline: every statistical look is counted and linked to its findings."
        )

    def start(self, dataset, request_id):
        root = self.settings.runs_dir
        root.mkdir(parents=True, exist_ok=True)
        with (root / ".publish.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            pending = total = 0
            for receipt_path in root.glob("r-*/launch.json"):
                receipt = json.loads(receipt_path.read_text())
                total += 1
                pending += receipt.get("state") in ("queued", "running", "uncertain")
                if receipt["request_id"] == request_id:
                    if receipt["dataset_hash"] != dataset["dataset_hash"]:
                        raise ValueError("This request ID belongs to another dataset.")
                    return {"run_id": receipt_path.parent.name, "existing": True}
            if pending >= self.settings.max_pending_runs:
                raise ValueError("The investigation queue is full. Wait for a current investigation to finish.")
            if self.settings.max_total_runs and total >= self.settings.max_total_runs:
                raise ValueError("This deployment has reached its investigation limit. Contact the operator.")
            case = self.settings.prepared_dir / dataset["dataset_hash"] / "cases" / dataset["case_id"]
            if not all((case / name).is_file() for name in ("case.json", "brief.md")):
                raise ValueError("Prepared dataset is unavailable. Upload it again.")
            from .holdout import receipt_path, saved_receipt
            meta = json.loads((case / "case.json").read_text())
            if meta.get("return_panel_id") and saved_receipt(self.settings, meta["return_panel_id"], receipt_path(self.settings, meta["return_panel_id"])) is not None:
                raise ValueError("Reserved data has been opened; new research in this family is closed.")
            run_id = "r-" + uuid.uuid4().hex[:12]
            staging = root / (".pending-" + run_id)
            staging.mkdir()
            try:
                (staging / "input").mkdir()
                for name in ("case.json", "brief.md"):
                    shutil.copyfile(case / name, staging / "input" / name)
                write_json(staging / "run.json", {
                    "run_id": run_id, "case_id": dataset["case_id"], "harness_level": "d",
                    "model_id": "stub" if self.demo_mode else self.model, "status": "running",
                    "started": dt.datetime.now(dt.timezone.utc).isoformat(), "claim_valid": None,
                    "demo_mode": self.demo_mode,
                })
                write_json(staging / "launch.json", {
                    "request_id": request_id, "dataset_hash": dataset["dataset_hash"],
                    "state": "queued", "demo_mode": self.demo_mode,
                    "model_id": "stub" if self.demo_mode else self.model,
                })
                staging.rename(root / run_id)
            except BaseException:
                shutil.rmtree(staging, ignore_errors=True)
                raise
            return {"run_id": run_id, "existing": False}
