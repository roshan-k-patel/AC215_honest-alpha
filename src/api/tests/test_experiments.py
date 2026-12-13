"""The experiment views: the evaluation key, paired comparisons, pipeline stage files, page links.
No model calls, no database, no external services."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.config import Settings
from api.db import MemoryRegistry
from api.evaluation import KEY_FIELDS

REPO = Path(__file__).resolve().parents[3]
STATIC = REPO / "src/api/api/static"


@pytest.fixture
def env(tmp_path):
    s = Settings(data_dir=tmp_path / "data", specs_dir=REPO / "specs", schemas_dir=REPO / "schemas",
                 database_url=None, team_id="team-t", git_commit="abc123")
    s.runs_dir.mkdir(parents=True)
    return TestClient(create_app(s, MemoryRegistry())), s


def _run(runs: Path, run_id: str, case_id: str, false_claims: int = 0, **key) -> None:
    d = runs / run_id
    d.mkdir(parents=True)
    run = {"run_id": run_id, "case_id": case_id, "harness_level": "a", "brief_framing": "neutral", "model_id": "m",
           "reasoning_effort": "medium", "suite_build_id": "b" * 16, "prompt_version": "task-template:aaaaaaaaaaaa",
           "schema_version": "claim:cccccccccccc", "status": "done", "claim_valid": True, "n_claims": false_claims} | key
    (d / "run.json").write_text(json.dumps(run))
    (d / "outcome.json").write_text(json.dumps({"case_id": case_id, "run_id": run_id, "valid_claim": True, "tier": 0,
                                                "false_claims": false_claims, "detections": 0, "per_candidate": []}))


# ---- (a) the evaluation key
def test_prompt_and_schema_versions_are_in_the_key():
    assert KEY_FIELDS[-2:] == ("prompt_version", "schema_version")


def test_runs_differing_only_in_prompt_version_are_two_groups(env):
    client, s = env
    _run(s.runs_dir, "r-p1", "c-aaaaaaaaaa")
    _run(s.runs_dir, "r-p2", "c-bbbbbbbbbb")
    _run(s.runs_dir, "r-p3", "c-aaaaaaaaaa", false_claims=1, prompt_version="task-template:bbbbbbbbbbbb")
    groups = client.get("/evaluation").json()
    assert len(groups) == 2 and len({g["eval_id"] for g in groups}) == 2
    by_prompt = {g["key"]["prompt_version"]: g for g in groups}
    first, second = by_prompt["task-template:aaaaaaaaaaaa"], by_prompt["task-template:bbbbbbbbbbbb"]
    assert first["n_runs"] == 2 and first["summary"]["false_positive_rate"] == 0.0
    assert second["n_runs"] == 1 and second["summary"]["false_positive_rate"] == 1.0
    # the labels say which field tells the two apart; the schema is the same, so it is not named
    assert first["label"].endswith("· prompt task-template:aaaaaaaaaaaa") and "schema" not in first["label"]
    assert client.get("/evaluation/" + second["eval_id"]).json()["cases"][0]["run_id"] == "r-p3"


def test_runs_differing_only_in_schema_version_are_two_groups(env):
    client, s = env
    _run(s.runs_dir, "r-s1", "c-aaaaaaaaaa")
    _run(s.runs_dir, "r-s2", "c-aaaaaaaaaa", schema_version="claim:dddddddddddd")
    groups = client.get("/evaluation").json()
    assert len(groups) == 2 and all("· schema claim:" in g["label"] and "prompt" not in g["label"] for g in groups)


def test_a_single_group_keeps_its_short_label(env):
    client, s = env
    _run(s.runs_dir, "r-one", "c-aaaaaaaaaa")
    (group,) = client.get("/evaluation").json()
    assert group["label"] == "free agent (a) · m, medium · neutral brief"
    assert group["key"]["prompt_version"] == "task-template:aaaaaaaaaaaa"


# ---- (b) comparisons
B, V1, V2 = "aaaaaaaaaaaa", "bbbbbbbbbbbb", "cccccccccccc"


def _metric(p: float) -> dict:
    return {"n_pairs": 10, "baseline_rate": 0.3, "variant_rate": 0.1, "difference": -0.2, "difference_ci95": [-0.5, 0.1],
            "both": 1, "variant_only": 0, "baseline_only": 2, "neither": 7, "mcnemar_p": p, "mcnemar_p_bonferroni": p}


def _result(baseline: str, variant: str) -> dict:
    key = {"suite_build_id": "b" * 16, "model_id": "m", "harness_level": "a", "brief_framing": "neutral",
           "reasoning_effort": "medium", "prompt_version": "task-template:aaaaaaaaaaaa", "schema_version": "claim:c", "code_commit": "abc"}
    return {"n_shared_cases": 20, "pairs_dropped_invalid": {"0": 0}, "n_variants_vs_baseline": 1,
            "baseline": {"key_id": baseline, "key": key}, "variant": {"key_id": variant, "key": key | {"prompt_version": "task-template:bbbbbbbbbbbb"}},
            "tiers": {"0": {"false_positive": _metric(0.5)}, "1": {"false_positive": _metric(0.5), "detection": _metric(0.4)}}}


def _ledger(runs: Path, *pairs) -> None:
    lines = [json.dumps({"at": f"2026-11-12T10:0{i}:00+00:00", "baseline_key_id": b, "variant_key_id": v,
                         "suite_build_ids": ["b" * 16], "n_shared_cases": 20}) for i, (b, v) in enumerate(pairs)]
    (runs / "comparisons.jsonl").write_text("\n".join(lines) + "\n")


def test_comparisons_empty_when_nothing_is_recorded(env):
    client, _ = env
    out = client.get("/comparisons").json()
    assert out["comparisons"] == [] and out["n_ledger_entries"] == 0 and out["n_unreadable_ledger_lines"] == 0


def test_comparisons_join_the_ledger_with_result_files(env):
    client, s = env
    _ledger(s.runs_dir, (B, V1), (B, V2), (B, V1))                    # V1 compared twice: still one variant
    with (s.runs_dir / "comparisons.jsonl").open("a") as f:
        f.write("this line is damaged\n")
    (s.runs_dir / "comparisons").mkdir()
    (s.runs_dir / "comparisons" / f"{B}-vs-{V1}.json").write_text(json.dumps(_result(B, V1)))
    out = client.get("/comparisons").json()
    assert out["n_ledger_entries"] == 3 and out["n_unreadable_ledger_lines"] == 1
    rows = {(c["baseline_key_id"], c["variant_key_id"]): c for c in out["comparisons"]}
    assert set(rows) == {(B, V1), (B, V2)}
    first, second = rows[(B, V1)], rows[(B, V2)]
    assert first["variant_index"] == 1 and second["variant_index"] == 2 and first["variants_tried"] == second["variants_tried"] == 2
    assert first["times_run"] == 2 and first["last_at"] > first["first_at"] and first["in_ledger"] is True
    assert first["result_file"] == f"{B}-vs-{V1}.json" and first["result"]["baseline"]["key"]["model_id"] == "m"
    # the file's adjusted p was for one variant; the current one uses today's count of two
    fp = first["result"]["tiers"]["0"]["false_positive"]
    assert fp["mcnemar_p_bonferroni"] == 0.5 and fp["mcnemar_p_bonferroni_current"] == 1.0
    assert first["result"]["tiers"]["1"]["detection"]["mcnemar_p_bonferroni_current"] == 0.8
    assert second["result"] is None and second["result_file"] is None and second["n_shared_cases"] == 20
    # newest first: V1 was compared last
    assert out["comparisons"][0]["variant_key_id"] == V1


def test_a_result_file_without_a_ledger_line_is_listed_and_flagged(env):
    client, s = env
    (s.runs_dir / "comparisons").mkdir()
    (s.runs_dir / "comparisons" / f"{B}-vs-{V2}.json").write_text(json.dumps(_result(B, V2)))
    (s.runs_dir / "comparisons" / "notes.json").write_text("[1, 2]")              # not a comparison: ignored
    (c,) = client.get("/comparisons").json()["comparisons"]
    assert c["in_ledger"] is False and c["variant_index"] is None and c["variants_tried"] == 0 and c["n_shared_cases"] == 20
    assert c["result"]["tiers"]["0"]["false_positive"]["mcnemar_p_bonferroni_current"] == 0.5


def test_comparison_files_do_not_disturb_the_run_listings(env):
    client, s = env
    _run(s.runs_dir, "r-one", "c-aaaaaaaaaa")
    _ledger(s.runs_dir, (B, V1))
    (s.runs_dir / "comparisons").mkdir()
    (s.runs_dir / "comparisons" / f"{B}-vs-{V1}.json").write_text(json.dumps(_result(B, V1)))
    assert [r["run_id"] for r in client.get("/runs").json()] == ["r-one"]
    assert len(client.get("/evaluation").json()) == 1
    assert client.get("/runs/comparisons").status_code == 404


# ---- (c) pipeline stages
STAGE_FIXTURE = Path(__file__).parent / "fixtures" / "stages"


def test_stages_returns_every_json_file_in_name_order(env, tmp_path):
    client, s = env
    _run(s.runs_dir, "r-pipe", "c-aaaaaaaaaa", harness_level="d")
    target = s.runs_dir / "r-pipe" / "stages"
    target.mkdir()
    names = sorted(p.name for p in STAGE_FIXTURE.glob("*.json"))
    assert names == ["00_params.json", "00_prompts.json", "01_hypotheses.json", "02_design.json", "03_results.json",
                     "04_audit.json", "05_robustness.json", "06_conditional.json"]
    for name in reversed(names):                                                   # written out of order on purpose
        (target / name).write_bytes((STAGE_FIXTURE / name).read_bytes())
    (target / "notes.txt").write_text("not a stage file")
    (target / "07_broken.json").write_text("{not json")
    out = client.get("/runs/r-pipe/stages").json()
    assert list(out) == names + ["07_broken.json"]
    assert out["01_hypotheses.json"] == json.loads((STAGE_FIXTURE / "01_hypotheses.json").read_text())
    assert out["00_prompts.json"]["hypothesis"].startswith("You propose")
    assert set(out["07_broken.json"]) == {"_error"}


def test_stages_is_empty_for_a_run_without_them_and_404_for_an_unknown_run(env):
    client, s = env
    _run(s.runs_dir, "r-free", "c-aaaaaaaaaa")
    assert client.get("/runs/r-free/stages").json() == {}
    assert client.get("/runs/r-missing/stages").status_code == 404
    assert client.get("/runs/../stages").status_code == 404


# ---- (d) one interface, (e) no launcher in this stack
def test_workspace_navigation_and_historical_deep_links(env):
    client, _ = env
    home = client.get("/workspace.html").text
    for href in ('href="#overview"', 'href="#datasets"', 'href="#ledger"', 'href="#experiments"'):
        assert href in home, href
    for page in ("/static/runs.html", "/evaluation.html", "/evaluation_run.html", "/run.html", "/log.html"):
        text = client.get(page).text
        assert '<a href="/workspace.html">Workspace</a>' in text and 'href="/static/runs.html"' in text, page
    script = (STATIC / "workspace.js").read_text()
    for needle in ("/comparisons", "/stages", "tab-pipeline", "experiments(generation)"):
        assert needle in script, needle


def test_start_a_run_stays_off_without_a_launcher(env):
    client, _ = env
    assert client.get("/capabilities").json()["can_start_run"] is False
    assert client.post("/runs", json={"dataset_hash": "a" * 64, "request_id": "b" * 32}).status_code == 503
