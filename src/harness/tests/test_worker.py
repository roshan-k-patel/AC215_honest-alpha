"""Interrupted jobs must not re-spend the ledger; process failures are visible."""
import json
import subprocess
import os
import sys
import time
from unittest.mock import Mock

from harness.worker import execute, recover


def test_idle_worker_exits_cleanly_on_deployment_termination(tmp_path):
    process = subprocess.Popen([sys.executable, '-m', 'harness.worker'],
                               env={**os.environ, 'RUNS_DIR': str(tmp_path)})
    try:
        deadline = time.monotonic() + 10
        while not (tmp_path / '.worker.lock').exists():
            assert process.poll() is None
            assert time.monotonic() < deadline
            time.sleep(.02)
        process.terminate()
        assert process.wait(timeout=5) == 0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()


def job(tmp_path, state="queued"):
    folder = tmp_path / "r-abcdef"
    folder.mkdir()
    (folder / "launch.json").write_text(json.dumps({"state": state, "demo_mode": True}))
    (folder / "run.json").write_text(json.dumps({"status": "done"}))
    return folder


def test_recovery_preserves_partial_evidence_and_never_replays(tmp_path, monkeypatch):
    folder = job(tmp_path, "running")
    (folder / "claim.json").write_text('{"claims": []}')
    recover(tmp_path)
    spawn = Mock()
    monkeypatch.setattr(subprocess, "Popen", spawn)
    execute(folder)
    assert not spawn.called
    assert json.loads((folder / "launch.json").read_text())["state"] == "uncertain"
    assert (folder / "claim.json").exists()


def test_completed_demo_and_nonzero_exit_are_distinct(tmp_path, monkeypatch):
    folder = job(tmp_path)
    spawn = Mock(return_value=Mock(wait=Mock(return_value=0)))
    monkeypatch.setattr(subprocess, "Popen", spawn)
    execute(folder)
    receipt = json.loads((folder / "launch.json").read_text())
    assert receipt["state"] == "finished" and "process_error" not in receipt
    assert "--stub" in spawn.call_args.args[0]
    execute(folder)
    assert spawn.call_count == 1
    receipt.update(state="queued", demo_mode=False, model_id="openrouter/openai/gpt-4.1-mini")
    (folder / "launch.json").write_text(json.dumps(receipt))
    spawn.return_value.wait.return_value = 1
    execute(folder)
    assert "--stub" not in spawn.call_args.args[0]
    assert spawn.call_args.kwargs["env"]["LLM_MODEL"] == "openrouter/openai/gpt-4.1-mini"
    assert "process_error" in json.loads((folder / "launch.json").read_text())
    assert json.loads((folder / "run.json").read_text())["claim_valid"] is False


def test_timeout_kills_child_and_preserves_failure_receipt(tmp_path, monkeypatch):
    folder = job(tmp_path)
    process = Mock(pid=123, wait=Mock(side_effect=[subprocess.TimeoutExpired("harness", 1), -9]))
    monkeypatch.setattr(subprocess, "Popen", Mock(return_value=process))
    kill = Mock()
    monkeypatch.setattr("harness.worker.os.killpg", kill)
    execute(folder, timeout=1)
    assert kill.call_count == 1
    assert "TimeoutExpired" in json.loads((folder / "launch.json").read_text())["process_error"]
    assert json.loads((folder / "run.json").read_text())["status"] == "failed"


def test_unpinned_live_job_is_refused_before_spending(tmp_path, monkeypatch):
    folder = job(tmp_path)
    (folder / "launch.json").write_text(json.dumps({"state": "queued", "demo_mode": False}))
    spawn = Mock()
    monkeypatch.setattr(subprocess, "Popen", spawn)
    execute(folder)
    assert not spawn.called
    assert json.loads((folder / "run.json").read_text())["claim_valid"] is False
