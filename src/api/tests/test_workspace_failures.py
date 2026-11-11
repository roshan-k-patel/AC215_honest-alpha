"""Established failure paths from the frontend adversarial review; no model calls."""
import json
from pathlib import Path
import runpy
import subprocess
from types import SimpleNamespace

from fastapi.testclient import TestClient

from api.app import create_app
from api.config import Settings
from api.db import MemoryRegistry

ROOT = Path(__file__).resolve().parents[3]
SAMPLE = ROOT / "src/generator/examples/user_upload"


def test_changed_research_inputs_cannot_silently_reuse_preparation(tmp_path):
    settings = Settings(tmp_path, ROOT / "specs", ROOT / "schemas", None, "review")
    client = TestClient(create_app(settings, registry=MemoryRegistry()))
    files = {key: (name, (SAMPLE / name).read_bytes()) for key, name in
             [("data", "panel.csv"), ("dictionary", "dictionary.csv"), ("hypotheses", "hypotheses.yaml")]}
    first = client.post("/datasets", files=files)
    assert first.status_code == 201
    digest = first.json()["dataset_hash"]
    before = {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    for changed in [
        {**files, "hypotheses": ("new.yaml", b"[]")},
        {key: value for key, value in files.items() if key != "dictionary"},
    ]:
        response = client.post("/datasets", files=changed)
        assert response.status_code == 409
        assert response.json()["dataset_hash"] == digest
    # Both columns are numeric, but changing the target is a different experiment.
    response = client.post("/datasets", files=files, data={"return_col": "accruals"})
    assert response.status_code == 409
    assert "column mappings" in response.json()["problems"][0]
    assert client.post("/datasets", files=files).status_code == 200
    assert before == {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_launcher_failure_preserves_original_report_and_exports_both_producers(tmp_path):
    launcher_type = runpy.run_path(str(ROOT / "scripts/frontend_preview.py"))["LocalBaselineLauncher"]
    settings = Settings(tmp_path, ROOT / "specs", ROOT / "schemas", None, "review")
    folder = settings.runs_dir / "r-final-then-error"
    folder.mkdir(parents=True)
    report = {"run_id": folder.name, "status": "done", "claim_valid": True,
              "usage": {"cost_usd": 0.12}, "wall_seconds": 20}
    original = json.dumps(report, indent=2).encode()
    (folder / "run.json").write_bytes(original)

    class FailedProcess:
        pid = 123

        def __init__(self, *args, **kwargs):
            pass

        def wait(self, **kwargs):
            return 1

        def poll(self):
            return 1

    launcher_type._execute.__globals__["subprocess"] = SimpleNamespace(
        Popen=FailedProcess, TimeoutExpired=subprocess.TimeoutExpired,
        SubprocessError=subprocess.SubprocessError, STDOUT=subprocess.STDOUT)
    launcher = launcher_type(settings, "/unused", "test", "unused")
    launcher._execute(tmp_path, folder, {"run_id": folder.name, "status": "running"}, {"state": "running"})
    assert (folder / "run.json").read_bytes() == original
    client = TestClient(create_app(settings, registry=MemoryRegistry()))
    record = client.get(f"/runs/{folder.name}/export").json()
    assert record["run"] == report
    assert record["launch"]["exit_code"] == 1
    assert "after writing its result" in record["launch"]["process_error"]
    assert client.get("/runs").json()[0]["status"] == "failed"


def test_damaged_transcript_and_untrusted_browser_requests(tmp_path):
    folder = tmp_path / "runs/r-damaged"
    folder.mkdir(parents=True)
    (folder / "run.json").write_text(json.dumps({"run_id": folder.name, "status": "done"}))
    event = {"kind": "ActionEvent", "event": {"tool_name": "terminal", "action": {"command": "echo evidence"}}}
    transcript = (json.dumps(event) + "\n") * 205 + '[]\n{"event": []}\n{"partial":'
    (folder / "transcript.jsonl").write_text(transcript)
    corrupt = tmp_path / "runs/r-corrupt-report"
    corrupt.mkdir()
    (corrupt / "run.json").write_text('{"unfinished":')
    build = runpy.run_path(str(ROOT / "scripts/frontend_preview.py"))["build_app"]
    app = build(SimpleNamespace(data_dir=tmp_path, empty=True, agent_python=None))
    client = TestClient(app, base_url="http://127.0.0.1:18771")
    assert client.get("/health").status_code == 200
    latest = client.get(f"/runs/{folder.name}/activity").json()
    assert latest["total"] == 205 and len(latest["events"]) == 200
    assert latest["events"][0]["index"] == 6
    assert latest["unreadable"] == 3 and latest["unreadable_lines"] == [206, 207, 208]
    source = client.get(f"/runs/{folder.name}/activity?event=1").json()
    assert source["events"][0]["index"] == 1 and source["requested_event"] == 1
    assert client.get(f"/runs/{folder.name}/transcript").content == transcript.encode()
    assert client.post("/datasets", headers={"Origin": "https://unrelated.example"}).status_code == 403
    assert client.post("/datasets", headers={"Origin": "http://["}).status_code == 403
    assert client.get("/health", headers={"Host": "rebound.example"}).status_code == 400
    assert client.get("/health", headers={"Origin": "http://127.0.0.1:18771"}).status_code == 200
