"""Focused frontend contract checks; no model calls or external services."""
import json
from pathlib import Path
import runpy
import threading
from types import SimpleNamespace

from fastapi.testclient import TestClient

from api.app import create_app
from api.config import Settings
from api.db import MemoryRegistry

ROOT = Path(__file__).resolve().parents[3]


def settings(tmp_path):
    return Settings(tmp_path, ROOT / "specs", ROOT / "schemas", None, "frontend-test")


def test_start_is_optional_and_requires_prepared_dataset(tmp_path):
    s = settings(tmp_path)
    body = {"dataset_hash": "a" * 64, "request_id": "b" * 32}
    client = TestClient(create_app(s, registry=MemoryRegistry()))
    assert client.get("/capabilities").json()["can_start_run"] is False
    assert client.post("/runs", json=body).status_code == 503

    class Launcher:
        model = "test"

        def start(self, dataset, request_id):
            raise AssertionError("Unknown datasets must never reach the launcher")

    client = TestClient(create_app(s, registry=MemoryRegistry(), launcher=Launcher()))
    assert client.post("/runs", json=body).status_code == 404
    assert client.post("/runs", json={**body, "command": "untrusted"}).status_code == 422


def test_duplicate_start_and_restart_do_not_repeat_effects(tmp_path):
    launcher_type = runpy.run_path(str(ROOT / "scripts/frontend_preview.py"))["LocalBaselineLauncher"]
    s = settings(tmp_path)
    dataset = {"dataset_hash": "a" * 64, "case_id": "u-test", "uploaded_at": "2026-11-10T00:00:00Z"}
    case = s.prepared_dir / dataset["dataset_hash"] / "cases/u-test"
    case.mkdir(parents=True)
    (case / "case.json").write_text("{}")
    started = []
    class DeferredThread:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def start(self):
            started.append(self)

    launcher_type.start.__globals__["threading"] = SimpleNamespace(Thread=DeferredThread, Lock=threading.Lock)
    registry = MemoryRegistry()
    registry.datasets[dataset["dataset_hash"]] = dataset
    launcher = launcher_type(s, "/unused/venv/bin/python", "test", "unused")
    client = TestClient(create_app(s, registry=registry, launcher=launcher))
    body = {"dataset_hash": dataset["dataset_hash"], "request_id": "b" * 32}
    first = client.post("/runs", json=body)
    repeated = client.post("/runs", json=body)
    assert first.status_code == repeated.status_code == 202
    assert repeated.json() == {"run_id": first.json()["run_id"], "existing": True}
    assert len(started) == 1
    assert client.post("/runs", json={**body, "request_id": "c" * 32}).status_code == 409
    restored = launcher_type(s, "/unused/venv/bin/python", "test", "unused")
    after_restart = TestClient(create_app(s, registry=registry, launcher=restored))
    assert after_restart.post("/runs", json=body).json() == repeated.json()
    assert after_restart.post("/runs", json={**body, "request_id": "c" * 32}).status_code == 409
    assert len(started) == 1


def test_activity_and_export_keep_missing_validation_distinct(tmp_path):
    s = settings(tmp_path)
    folder = s.runs_dir / "r-test"
    folder.mkdir(parents=True)
    run = {"run_id": "r-test", "status": "done", "claim_valid": True,
           "recorded_example": {"source": "test fixture"}}
    claim = {"claims": [{"variable": "V1", "t_stat": 3.2}]}
    (folder / "run.json").write_text(json.dumps(run))
    (folder / "claim.json").write_text(json.dumps(claim))
    event = {"kind": "MessageEvent", "event": {"llm_message": {
        "role": "assistant", "content": [{"type": "text", "text": "Inspecting V1"}]}}}
    (folder / "transcript.jsonl").write_text(json.dumps(event) + '\n{"unfinished":')
    client = TestClient(create_app(s, registry=MemoryRegistry()))
    activity = client.get("/runs/r-test/activity").json()
    assert activity["total"] == 1
    assert "Inspecting V1" in activity["events"][0]["text"]
    assert client.get("/runs/r-test/transcript").content == (folder / "transcript.jsonl").read_bytes()
    exported = client.get("/runs/r-test/export")
    assert "attachment" in exported.headers["content-disposition"]
    assert exported.json()["claim"] == claim
    assert exported.json()["outcome"] is None
    assert client.get("/runs").json()[0]["recorded_example"] == run["recorded_example"]
    (folder / "outcome.json").write_text(json.dumps({"per_candidate": [{"variable": "V1", "passes_holdout": False}]}))
    assert client.get("/runs/r-test/export").json()["outcome"]["per_candidate"][0]["passes_holdout"] is False
    assert client.get("/runs/missing/activity").status_code == 404
    assert client.get("/runs/missing/export").status_code == 404
