"""Restore from disk (api/restore.py): the service without Postgres rebuilds its in-memory
registry and search index from the files under data_dir, so a restart loses nothing on disk.
No Docker, no network: the hash embedder stands in for the embedding model."""

import dataclasses
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.config import Settings
from api.db import MemoryRegistry

REPO = Path(__file__).resolve().parents[3]
SAMPLE = REPO / "src" / "generator" / "examples" / "user_upload"
RECORDED = REPO / "evidence" / "v2"
RECORDED_RUN_ID = json.loads((RECORDED / "run.json").read_text())["run_id"]


@pytest.fixture
def settings(tmp_path):
    seed = tmp_path / "seed" / "evidence-v2"
    seed.mkdir(parents=True)
    for name in ("run.json", "claim.json", "outcome.json", "transcript.jsonl"):
        (seed / name).write_bytes((RECORDED / name).read_bytes())
    return Settings(data_dir=tmp_path / "data", specs_dir=REPO / "specs", schemas_dir=REPO / "schemas",
                    database_url=None, team_id="team-t", restore_from_disk=True, seed_runs_dir=tmp_path / "seed",
                    restore_refresh_seconds=0.0)


def _start(s: Settings) -> TestClient:
    """One service start: a new registry and a new index, as after a restart."""
    return TestClient(create_app(s, MemoryRegistry()))


def _sample_files() -> dict:
    return {"data": ("panel.csv", (SAMPLE / "panel.csv").read_bytes(), "text/csv"),
            "dictionary": ("dictionary.csv", (SAMPLE / "dictionary.csv").read_bytes(), "text/csv"),
            "hypotheses": ("hypotheses.yaml", (SAMPLE / "hypotheses.yaml").read_bytes(), "application/x-yaml")}


def _upload(client: TestClient) -> str:
    r = client.post("/datasets", files=_sample_files())
    assert r.status_code == 201, r.text
    return r.json()["dataset_hash"]


def test_first_start_seeds_the_recorded_run_and_indexes_it(settings):
    client = _start(settings)
    runs = {r["run_id"]: r for r in client.get("/runs").json()}
    assert RECORDED_RUN_ID in runs and runs[RECORDED_RUN_ID]["status"] == "done"
    folder = settings.runs_dir / RECORDED_RUN_ID
    assert (folder / "transcript.jsonl").read_bytes() == (RECORDED / "transcript.jsonl").read_bytes()
    assert json.loads((folder / "run.json").read_text())["recorded_example"]["source"] == "evidence-v2"
    hits = client.get("/ask", params={"q": "decile portfolios long short t-statistic"}).json()["hits"]
    assert hits and all(h["run_id"] == RECORDED_RUN_ID for h in hits)


def test_restart_keeps_the_uploaded_dataset_and_the_index(settings):
    first = _start(settings)
    digest = _upload(first)
    assert [d["dataset_hash"] for d in first.get("/datasets").json()] == [digest]

    second = _start(settings)                                  # nothing carried over in memory
    listed = second.get("/datasets").json()
    assert [d["dataset_hash"] for d in listed] == [digest]
    assert listed[0]["prepare_manifest"]["dataset_id"] == listed[0]["case_id"]
    assert [c["case_id"] for c in second.get("/cases").json()] == [listed[0]["case_id"]]
    assert second.get("/ask", params={"q": "decile portfolios"}).json()["hits"]
    # the same upload again is recognised as already prepared
    again = second.post("/datasets", files=_sample_files())
    assert again.status_code == 200 and again.json()["existing"] is True
    # the same CSV without its dictionary and hypotheses is a conflict, and the saved preparation stays
    bare = second.post("/datasets", files={"data": ("panel.csv", (SAMPLE / "panel.csv").read_bytes(), "text/csv")})
    assert bare.status_code == 409 and bare.json()["dataset_hash"] == digest


def test_a_second_instance_sees_an_upload_taken_by_the_first(settings):
    a, b = _start(settings), _start(settings)                  # two instances on one data folder
    assert b.get("/datasets").json() == []
    digest = _upload(a)
    assert [d["dataset_hash"] for d in b.get("/datasets").json()] == [digest]


def test_seed_is_copied_only_into_an_empty_runs_folder(settings):
    mine = settings.runs_dir / "r-mine"
    mine.mkdir(parents=True)
    (mine / "run.json").write_text(json.dumps({"run_id": "r-mine", "case_id": "u-1", "status": "done"}))
    client = _start(settings)
    assert [r["run_id"] for r in client.get("/runs").json()] == ["r-mine"]
    assert not (settings.runs_dir / RECORDED_RUN_ID).exists()


def test_a_damaged_transcript_does_not_stop_the_start(settings):
    bad = settings.runs_dir / "r-bad"
    bad.mkdir(parents=True)
    (bad / "run.json").write_text(json.dumps({"run_id": "r-bad", "case_id": "u-1", "status": "done"}))
    (bad / "transcript.jsonl").write_text("{not json\n")
    client = _start(settings)
    assert client.get("/health").status_code == 200
    assert client.app.state.restored["index"]["failed"] == 1


def test_restore_is_off_by_default(settings):
    _upload(_start(settings))
    off = dataclasses.replace(settings, restore_from_disk=False)
    client = _start(off)
    assert client.get("/datasets").json() == []
    assert not hasattr(client.app.state, "restored")


def test_runs_can_be_read_from_a_separate_folder_and_only_the_named_folder_is_indexed(settings, tmp_path):
    """RUNS_DIR and RESTORE_INDEX_DIR: a read-only set of runs beside the data folder. Every run in it
    is listed and counted; only the runs under the index folder are embedded at start."""
    packed = tmp_path / "packed"
    for i in range(3):
        folder = packed / f"r-packed-{i}"
        folder.mkdir(parents=True)
        run = json.loads((RECORDED / "run.json").read_text()) | {"run_id": folder.name}
        (folder / "run.json").write_text(json.dumps(run))
        (folder / "transcript.jsonl").write_bytes((RECORDED / "transcript.jsonl").read_bytes())
    s = dataclasses.replace(settings, runs_dir_override=packed, restore_index_dir=tmp_path / "seed")
    client = _start(s)
    assert s.runs_dir == packed
    assert {r["run_id"] for r in client.get("/runs").json()} == {"r-packed-0", "r-packed-1", "r-packed-2"}
    summary = client.get("/log", params={"groups": 1}).json()["summary"]
    assert summary["runs"] == 3
    hits = client.get("/ask", params={"q": "decile portfolios long short t-statistic"}).json()["hits"]
    assert hits and all(h["run_id"] == RECORDED_RUN_ID for h in hits), "a run outside the index folder was embedded"
    assert not (tmp_path / "data" / "runs" / RECORDED_RUN_ID).exists(), "the seed was copied although runs are read elsewhere"


def test_suite_names_come_from_a_file_beside_packed_runs_when_there_is_no_registry(settings, tmp_path):
    packed = tmp_path / "packed"
    folder = packed / "r-packed-0"
    folder.mkdir(parents=True)
    run = json.loads((RECORDED / "run.json").read_text()) | {"run_id": folder.name, "suite_build_id": "b-123"}
    (folder / "run.json").write_text(json.dumps(run))
    (folder / "outcome.json").write_bytes((RECORDED / "outcome.json").read_bytes())
    (packed / "suite_versions.json").write_text(json.dumps({"b-123": "v9_named"}))
    client = _start(dataclasses.replace(settings, runs_dir_override=packed, restore_index_dir=tmp_path / "seed"))
    groups = client.get("/evaluation").json()
    assert groups and groups[0]["key"]["suite_version"] == "v9_named"


def test_counted_tests_are_loaded_from_a_file_beside_packed_runs(settings, tmp_path):
    packed = tmp_path / "packed"
    folder = packed / "r-packed-0"
    folder.mkdir(parents=True)
    (folder / "run.json").write_text(json.dumps(json.loads((RECORDED / "run.json").read_text()) | {"run_id": folder.name}))
    row = {"id": 1, "family_id": "r-packed-0|c-1", "run_id": "r-packed-0", "case_id": "c-1", "test_index": 1, "family_seq": 2,
           "spec_hash": "sha256:x", "spec": {"variables": ["V1", "V2"], "direction": "positive"},
           "result": {"hurdle": 2.24, "results": []}, "status": "ok", "looks": 2, "repeat_of": None, "created": "2026-11-12T10:00:00+00:00"}
    (packed / "registry_tests.jsonl").write_text(json.dumps(row) + "\n")
    client = _start(dataclasses.replace(settings, runs_dir_override=packed, restore_index_dir=tmp_path / "seed"))
    log = client.get("/log", params={"groups": 5, "kind": "all"}).json()
    assert log["summary"]["tests"] == 1 and len(log["groups"]) == 1
    assert [t["test_index"] for t in client.get("/runs/r-packed-0").json()["tests"]] == [1]


def test_search_says_what_it_covers_and_which_run_a_passage_is_from(settings):
    client = _start(settings)
    cover = client.get("/ask/index").json()
    assert cover["runs"] == 1 and cover["passages"] > 0
    out = client.get("/ask", params={"q": "decile portfolios long short t-statistic"}).json()
    assert out["index"] == cover
    hit = out["hits"][0]
    assert hit["case_id"] and set(hit["run"]) == {"harness_level", "brief_framing", "model_id", "status"} and hit["run"]["model_id"]


def test_index_says_it_is_held_in_memory_and_rebuilt_at_start(settings):
    ix = _start(settings).get("/ask/index").json()
    assert ix["store"] == "memory" and ix["rebuilt_at_start"] is True and ix["reachable"] is True
    assert ix["run_ids_total"] == ix["runs"] == 1 and ix["run_info"][ix["run_ids"][0]]["model_id"]
