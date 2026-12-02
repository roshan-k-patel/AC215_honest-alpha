"""Queue contracts: restart-safe idempotency, isolation and truthful capabilities."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.db import MemoryRegistry
from api.queue import QueueLauncher
from api.runs import get_run, list_runs
from .test_workspace import settings


def prepared(s):
    dataset = {"dataset_hash": "a" * 64, "case_id": "u-test", "uploaded_at": "2026-12-01"}
    folder = s.prepared_dir / dataset["dataset_hash"] / "cases" / dataset["case_id"]
    folder.mkdir(parents=True)
    for name in ("case.json", "brief.md", "train.parquet", "holdout.parquet", "truth.json"):
        (folder / name).write_text("{}")
    return dataset


def test_concurrent_duplicate_survives_restart_and_copies_only_metadata(tmp_path):
    s = settings(tmp_path)
    dataset = prepared(s)
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(lambda _: QueueLauncher(s).start(dataset, "b" * 32), range(8)))
    assert len({r["run_id"] for r in results}) == 1
    assert sum(not r["existing"] for r in results) == 1
    result = QueueLauncher(s).start(dataset, "b" * 32)
    assert result["existing"]
    folder = s.runs_dir / result["run_id"]
    assert {p.name for p in (folder / "input").iterdir()} == {"case.json", "brief.md"}
    assert json.loads((folder / "launch.json").read_text())["state"] == "queued"
    with pytest.raises(ValueError, match="another dataset"):
        QueueLauncher(s).start({**dataset, "dataset_hash": "c" * 64}, "b" * 32)


def test_configured_app_launches_and_labels_demo(tmp_path):
    s = replace(settings(tmp_path), queue_enabled=True)
    dataset = prepared(s)
    registry = MemoryRegistry()
    registry.datasets[dataset["dataset_hash"]] = dataset
    client = TestClient(create_app(s, registry=registry))
    caps = client.get("/capabilities").json()
    assert caps["can_start_run"] and caps["demo_mode"]
    assert caps["analysis_mode"] == "controlled"
    assert "no LLM" in caps["model"]
    assert client.post("/runs", json={"dataset_hash": dataset["dataset_hash"], "request_id": "b" * 32}).status_code == 202
    with pytest.raises(ValueError, match="LLM_MODEL"):
        QueueLauncher(replace(s, demo_mode=False))


def test_missing_prepared_input_does_not_publish(tmp_path):
    s = settings(tmp_path)
    with pytest.raises(ValueError, match="unavailable"):
        QueueLauncher(s).start({"dataset_hash": "a" * 64, "case_id": "u-test", "uploaded_at": "2026-12-01"}, "b" * 32)
    assert not list(s.runs_dir.glob("r-*"))


def test_pipeline_counter_is_one_investigation_with_its_tests(tmp_path):
    folder = tmp_path / "r-abc"
    folder.mkdir()
    (folder / "run.json").write_text(json.dumps({"run_id": "r-abc", "test_interface_run_id": "r-def", "status": "done"}))
    class Registry:
        def list_runs(self):
            return [{"run_id": "r-def", "started": "2026-12-01"}]
        def run_tests(self, run_id):
            return [{"run_id": run_id, "look_seq": 1}]
    rows = list_runs(tmp_path, Registry())
    assert len(rows) == 1 and rows[0]["run_id"] == "r-abc"
    assert get_run(tmp_path, Registry(), "r-abc")["tests"][0]["run_id"] == "r-def"


def test_ledger_bookkeeping_is_not_presented_as_a_running_investigation(tmp_path):
    class Registry:
        def list_runs(self):
            return [{"run_id": "r-abc", "status": "running", "model_id": None}]
        def run_tests(self, run_id):
            return [{"run_id": run_id}]
    assert list_runs(tmp_path, Registry())[0]["status"] == "ledger_only"
    record = get_run(tmp_path, Registry(), "r-abc")
    assert record["run"]["status"] == "ledger_only"
    assert record["claim"] is None and len(record["tests"]) == 1
