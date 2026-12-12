"""A dataset's history of counted looks, and the ledger's kind filter. No model, no database."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from generator.stats import bonferroni_hurdle

from api.app import create_app
from api.config import Settings
from api.db import CaseRow, DatasetRow, FamilyRow, MemoryRegistry, family_id_for

REPO = Path(__file__).resolve().parents[3]
PANEL, OTHER_PANEL, TEAM = "rp1:" + "a" * 64, "rp1:" + "b" * 64, "team-t"
FAMILY = family_id_for(PANEL, TEAM)
H1, H2, H3 = "1" * 64, "2" * 64, "3" * 64          # two uploads of the same returns, and one of other returns


@pytest.fixture
def env(tmp_path):
    s = Settings(data_dir=tmp_path / "data", specs_dir=REPO / "specs", schemas_dir=REPO / "schemas",
                 database_url=None, team_id=TEAM, git_commit="abc123")
    s.runs_dir.mkdir(parents=True)
    db = MemoryRegistry()
    for digest, case, panel in ((H1, "u-0000000001", PANEL), (H2, "u-0000000002", PANEL), (H3, "u-0000000003", OTHER_PANEL)):
        db.register_dataset(CaseRow(case, "user", "fp1:" + "c" * 64, panel),
                            DatasetRow(digest, TEAM, panel, case, {"dataset_hash": digest}, {"return_panel_id": panel}),
                            FamilyRow(family_id_for(panel, TEAM), "research", panel, TEAM))
    return TestClient(create_app(s, db)), s, db


class Log:
    """Appends tests rows as the test interface would: a new test takes the next count, a repeat
    and a rejection add nothing."""

    def __init__(self, db: MemoryRegistry):
        self.db, self.seq = db, {}

    def add(self, family: str, run: str, case: str, variable: str, kind: str = "counted", minute: int = 0) -> None:
        n = self.seq.get(family, 0)
        row = {"id": len(self.db.tests) + 1, "family_id": family, "run_id": run, "case_id": case, "test_index": 1,
               "spec_hash": "sha256:" + f"{len(self.db.tests):064x}", "spec": {"variables": [variable]},
               "created": f"2026-11-12T10:{minute:02d}:00+00:00"}
        if kind == "counted":
            n += 1
            self.seq[family] = n
            row |= {"family_seq": n, "status": "ok", "looks": 1, "repeat_of": None,
                    "result": {"hurdle": round(bonferroni_hurdle(n), 4), "results": [{"variable": variable, "signed_t": 2.5}]}}
        elif kind == "repeat":
            row |= {"family_seq": None, "status": "ok", "looks": 0, "repeat_of": 1,
                    "result": {"hurdle": round(bonferroni_hurdle(max(n, 1)), 4), "results": [{"variable": variable, "signed_t": 2.5}]}}
        else:
            row |= {"family_seq": None, "status": "rejected", "looks": 0, "repeat_of": None, "result": None,
                    "spec": {"variables": [variable], "_errors": ["not a candidate"]}}
        self.db.tests.append(row)


def _claim(runs: Path, run_id: str, variables: list[str]) -> None:
    (runs / run_id).mkdir(parents=True, exist_ok=True)
    (runs / run_id / "claim.json").write_text(json.dumps({"claims": [{"variable": v} for v in variables]}))


def _three_runs(db: MemoryRegistry, runs: Path) -> None:
    log = Log(db)
    for i, v in enumerate(("V1", "V2", "V3")):                       # run 1, on the first upload: three looks
        log.add(FAMILY, "r-0001", "u-0000000001", v, minute=i)
    for i, v in enumerate(("V1", "V2")):                             # run 2, same upload: every test is a repeat
        log.add(FAMILY, "r-0002", "u-0000000001", v, kind="repeat", minute=10 + i)
    log.add(FAMILY, "r-0003", "u-0000000002", "V9", kind="rejected", minute=20)   # run 3, a re-upload of the same returns
    for i, v in enumerate(("V4", "V5")):
        log.add(FAMILY, "r-0003", "u-0000000002", v, minute=21 + i)
    log.add("r-eval|c-0000000009", "r-eval", "c-0000000009", "V1", minute=30)    # a benchmark run: its own family
    log.add(family_id_for(OTHER_PANEL, TEAM), "r-0004", "u-0000000003", "V1", minute=31)   # other returns
    _claim(runs, "r-0001", ["V1"])
    _claim(runs, "r-0002", ["V1"])
    _claim(runs, "r-0003", [])


def test_history_counts_current_team_even_if_another_team_uploaded_first(env):
    client, s, db = env
    _three_runs(db, s.runs_dir)
    db.datasets[H1]["team_id"] = "first-uploader-other-team"
    h = client.get(f"/datasets/{H1}/history").json()
    assert h["family_id"] == FAMILY and h["case_id"] == "u-0000000001"
    assert h["count_now"] == 5 and h["bar_now"] == pytest.approx(bonferroni_hurdle(5), abs=1e-4)
    assert h["bar_first_look"] == 1.96 and h["bar_next"] == pytest.approx(bonferroni_hurdle(6), abs=1e-4)
    assert (h["n_calls"], h["n_repeats"], h["n_rejected"]) == (8, 2, 1)
    r1, r2, r3 = h["runs"]
    assert [r["run_id"] for r in h["runs"]] == ["r-0001", "r-0002", "r-0003"]            # in time order
    assert (r1["count_before"], r1["looks_added"], r1["count_after"]) == (0, 3, 3)
    assert r1["bar_after"] == pytest.approx(bonferroni_hurdle(3), abs=1e-4) and r1["claims"] == ["V1"]
    # the second run repeated stored tests: it added nothing and the bar did not move
    assert (r2["count_before"], r2["looks_added"], r2["count_after"], r2["n_repeats"]) == (3, 0, 3, 2)
    assert r2["bar_after"] == pytest.approx(bonferroni_hurdle(3), abs=1e-4)
    # the third run was on a re-upload of the same returns: it starts from the count the others left
    assert (r3["count_before"], r3["looks_added"], r3["count_after"], r3["n_rejected"]) == (3, 2, 5, 1)
    assert r1["on_this_upload"] is True and r3["on_this_upload"] is False and r3["other_uploads"] == ["u-0000000002"]
    assert r3["claims"] == []                                                            # a claim file with no claim


def test_a_reupload_of_the_same_returns_shows_the_same_history(env):
    client, s, db = env
    _three_runs(db, s.runs_dir)
    a, b = client.get(f"/datasets/{H1}/history").json(), client.get(f"/datasets/{H2}/history").json()
    assert b["count_now"] == a["count_now"] == 5 and b["family_id"] == a["family_id"] and b["group_id"] == a["group_id"]
    assert [r["on_this_upload"] for r in b["runs"]] == [False, False, True]
    # other returns have their own count
    c = client.get(f"/datasets/{H3}/history").json()
    assert c["count_now"] == 1 and [r["run_id"] for r in c["runs"]] == ["r-0004"]


def test_a_dataset_nobody_has_tested_has_an_empty_history(env):
    client, _, _ = env
    h = client.get(f"/datasets/{H1}/history")
    assert h.status_code == 200
    body = h.json()
    assert body["count_now"] == 0 and body["runs"] == [] and body["bar_now"] is None
    assert body["bar_first_look"] == 1.96 and body["bar_next"] == pytest.approx(1.96, abs=0.001)


def test_an_unknown_dataset_is_404(env):
    client, _, _ = env
    assert client.get("/datasets/" + "9" * 64 + "/history").status_code == 404


def test_a_run_without_a_claim_file_reports_none(env):
    client, s, db = env
    Log(db).add(FAMILY, "r-0007", "u-0000000001", "V1")
    assert client.get(f"/datasets/{H1}/history").json()["runs"][0]["claims"] is None


def test_a_pipeline_run_is_shown_under_its_run_folder(env):
    """A pipeline run sends the interface a fresh id per launch. The history shows the run folder,
    with its claim, and keeps the interface id beside it."""
    client, s, db = env
    log = Log(db)
    log.add(FAMILY, "r-0f0f0f0f0f0f", "u-0000000001", "V1")
    log.add(FAMILY, "r-0f0f0f0f0f0f", "u-0000000001", "V2", minute=1)
    folder = s.runs_dir / "r-upload-demo-1"
    folder.mkdir(parents=True)
    (folder / "run.json").write_text(json.dumps({"run_id": "r-upload-demo-1", "case_id": "u-0000000001",
                                                 "test_interface_run_id": "r-0f0f0f0f0f0f"}))
    (folder / "claim.json").write_text(json.dumps({"claims": [{"variable": "V2"}]}))
    # a run on another case that happens to carry the same interface id is not matched
    other = s.runs_dir / "r-elsewhere"
    other.mkdir()
    (other / "run.json").write_text(json.dumps({"run_id": "r-elsewhere", "case_id": "c-0000000009",
                                                "test_interface_run_id": "r-0f0f0f0f0f0f"}))
    (run,) = client.get(f"/datasets/{H1}/history").json()["runs"]
    assert run["run_id"] == "r-upload-demo-1" and run["interface_run_id"] == "r-0f0f0f0f0f0f"
    assert run["claims"] == ["V2"] and run["looks_added"] == 2


def test_the_ledger_filter_is_applied_before_the_limit(env):
    client, s, db = env
    _three_runs(db, s.runs_dir)
    log = Log(db)
    for i in range(6):                                               # six later benchmark runs bury the research groups
        log.add(f"r-late{i}|c-0000000009", f"r-late{i}", "c-0000000009", "V1", minute=40 + i)
    everything = client.get("/log", params={"groups": 5}).json()
    assert everything["kind"] == "all" and {g["kind"] for g in everything["groups"]} == {"eval"}     # the old behaviour
    research = client.get("/log", params={"groups": 5, "kind": "research"}).json()
    assert {g["kind"] for g in research["groups"]} == {"research"} and len(research["groups"]) == 2
    assert {g["family_id"] for g in research["groups"]} == {FAMILY, family_id_for(OTHER_PANEL, TEAM)}
    bench = client.get("/log", params={"groups": 3, "kind": "eval"}).json()
    assert [g["kind"] for g in bench["groups"]] == ["eval"] * 3
    assert client.get("/log", params={"kind": "other"}).status_code == 422
