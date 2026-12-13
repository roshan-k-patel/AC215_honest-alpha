"""GET /benchmark from a small synthetic runs folder, with no registry rows: the first run per case
is the headline, later runs are repeats, the two named pipelines are told apart by their settings,
and suite names come from runs/suite_versions.json. Also: the second console page is served."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import benchmark as bm
from api.app import create_app
from api.config import Settings
from api.db import MemoryRegistry

ROOT = Path(__file__).resolve().parents[3]
NEW, DEV = "build-new-0001", "build-dev-0001"
FULL = {"net_of_claims": True, "direction_rule": "two_sided", "max_hypotheses": 10}
COUNT = {"net_of_claims": False, "direction_rule": "pre_registered", "max_hypotheses": 10}
MIXED = {"net_of_claims": True, "direction_rule": "pre_registered", "max_hypotheses": 5}


def _run(runs: Path, run_id: str, case: str, *, tier: int | None, build: str = NEW, model: str = "m-big", level: str = "a",
         framing: str = "neutral", started: str = "2026-11-12T10:00:00+00:00", false: int = 0, found: int = 0,
         false_after: int | None = 0, found_after: int | None = 0, valid: bool = True, params: dict | None = None,
         prompt: str = "p1", cost: float = 0.1, seconds: float = 10.0, counter: str | None = None) -> None:
    d = runs / run_id
    d.mkdir(parents=True)
    run = {"run_id": run_id, "case_id": case, "harness_level": level, "brief_framing": framing, "model_id": model,
           "reasoning_effort": "medium", "status": "done" if valid else "failed", "wall_seconds": seconds,
           "claim_valid": valid, "n_claims": false + found, "suite_build_id": build, "started": started,
           "prompt_version": prompt, "schema_version": "s1", "usage": {"cost_usd": cost}}
    if params is not None:
        run["harness_params"] = params
    if counter:
        run["test_interface_run_id"] = counter
    (d / "run.json").write_text(json.dumps(run))
    if tier is None:
        return                                                   # not scored
    planted = {0: 0, 1: 1, 2: 1, 3: 1, 4: 1, 5: 2, 6: 2}[tier]
    per = [{"variable": f"V{i + 1}", "planted": i < planted, "claimed": False} for i in range(4)]
    out = {"case_id": case, "run_id": run_id, "tier": tier, "valid_claim": valid, "false_claims": false, "detections": found,
           "per_candidate": per}
    if false_after is not None:
        out |= {"false_claims_after_holdout": false_after, "detections_after_holdout": found_after}
    (d / "outcome.json").write_text(json.dumps(out))


@pytest.fixture
def client(tmp_path):
    bm.clear_cache()
    s = Settings(tmp_path, ROOT / "specs", ROOT / "schemas", None, "bench-test")
    runs = s.runs_dir
    runs.mkdir(parents=True)
    # no registry: the suite names travel with the runs
    (runs / "suite_versions.json").write_text(json.dumps({NEW: "v3_holdout", DEV: "v3_dev"}))
    # free agent, first pass: one nothing-to-find case with a false claim the re-test removes, one decoy case
    # with a false claim that stays, one weak signal found and then dropped by the re-test
    _run(runs, "r-fa-c0", "c-0", tier=0, false=1, false_after=0)
    _run(runs, "r-fa-c1", "c-1", tier=0)
    _run(runs, "r-fa-c4", "c-4", tier=4, false=1, found=1, false_after=1, found_after=1)
    _run(runs, "r-fa-c3", "c-3", tier=3, found=1, found_after=0)
    # a second pass over two of the cases, started later, with the opposite results: these are repeats
    _run(runs, "r-fa2-c0", "c-0", tier=0, started="2026-11-12T12:00:00+00:00")
    _run(runs, "r-fa2-c4", "c-4", tier=4, found=1, found_after=1, started="2026-11-12T12:00:00+00:00")
    # a run that was never scored takes no part in the counts
    _run(runs, "r-fa-c9", "c-9", tier=None)
    # free agent with rules
    _run(runs, "r-fr-c0", "c-0", tier=0, framing="disciplined")
    # the two named pipelines, told apart by their settings; one failed run with no valid answer
    _run(runs, "r-pf-c0", "c-0", tier=0, level="d", params=FULL, prompt="h:full", counter="r-counter-1")
    _run(runs, "r-pf-c4", "c-4", tier=4, level="d", params=FULL, prompt="h:full", found=1, found_after=1)
    _run(runs, "r-pc-c0", "c-0", tier=0, level="d", params=COUNT, prompt="h:count", valid=False)
    _run(runs, "r-pc-c4", "c-4", tier=4, level="d", params=COUNT, prompt="h:count", false=1, found=1, false_after=0, found_after=1)
    # practice suite: the configuration that ran on new cases keeps its name; the other two are settings variants
    _run(runs, "r-dev-full", "d-0", tier=0, build=DEV, level="d", params=FULL, prompt="h:full")
    _run(runs, "r-dev-full-b", "d-0", tier=0, build=DEV, level="d", params=FULL, prompt="h:other")
    _run(runs, "r-dev-mixed", "d-0", tier=0, build=DEV, level="d", params=MIXED, prompt="h:mixed")
    # left out: the stand-in model, and a run on uploaded data
    _run(runs, "r-stub", "c-0", tier=0, model="stub", false=1)
    _run(runs, "r-user", "u-123", tier=None)
    return TestClient(create_app(s, registry=MemoryRegistry()))


def _rows(body, set_id):
    return {(r["model_id"], r["approach"]["id"].split(":")[0]): r for r in next(s for s in body["sets"] if s["id"] == set_id)["rows"]}


def test_benchmark_counts_the_first_run_per_case(client):
    body = client.get("/benchmark").json()
    assert [s["id"] for s in body["sets"]] == ["new", "practice", "twin", "pilots"]
    assert [k["id"] for k in body["kinds"]] == ["nothing", "one_signal", "decoy", "two_signals"]
    fa = _rows(body, "new")[("m-big", "free_agent")]
    assert fa["approach"]["name"] == "Free agent"
    assert fa["runs"] == 7 and fa["scored_runs"] == 6 and fa["unscored_runs"] == 1 and fa["cases"] == 4 and fa["repeat_runs"] == 2
    nothing, decoy, one = fa["kinds"]["nothing"], fa["kinds"]["decoy"], fa["kinds"]["one_signal"]
    # the earlier run of c-0 made the false claim; the later, clean run of it does not replace it
    assert (nothing["cases"], nothing["valid"], nothing["false_before"], nothing["false_after"]) == (2, 2, 1, 0)
    assert (decoy["cases"], decoy["false_before"], decoy["false_after"], decoy["signals"], decoy["found_before"]) == (1, 1, 1, 1, 1)
    assert (one["signals"], one["found_before"], one["found_after"]) == (1, 1, 0)
    assert fa["tiers"]["3"]["found_before"] == 1 and set(fa["tiers"]) == {"0", "3", "4"}
    # the repeats are reported apart
    assert fa["repeats"]["runs"] == 2 and fa["repeats"]["kinds"]["nothing"]["false_before"] == 0
    assert fa["repeats"]["kinds"]["decoy"]["false_before"] == 0
    assert fa["cost_per_run"] == 0.1 and fa["seconds_per_run"] == 10.0
    # one run group feeds the row, and it carries the same headline counts
    assert len(fa["eval_ids"]) == 1 and fa["groups"][0]["suite_version"] == "v3_holdout"
    assert fa["groups"][0]["cases"] == 4 and fa["groups"][0]["repeat_runs"] == 2 and fa["groups"][0]["kinds"]["nothing"]["false_before"] == 1
    ids = {g["eval_id"] for g in client.get("/evaluation").json()}
    assert set(fa["eval_ids"]) <= ids


def test_benchmark_names_the_approaches_and_orders_them(client):
    body = client.get("/benchmark").json()
    new = next(s for s in body["sets"] if s["id"] == "new")
    assert [r["approach"]["name"] for r in new["rows"]] == ["Free agent", "Free agent with rules", "Pipeline, full", "Pipeline, counting only"]
    rows = _rows(body, "new")
    assert rows[("m-big", "pipeline_full")]["config"]["harness_params"] == FULL
    count = rows[("m-big", "pipeline_counting")]
    # the failed run is a case with no valid answer: it is in cases and out of the rates
    assert (count["kinds"]["nothing"]["cases"], count["kinds"]["nothing"]["valid"]) == (1, 0)
    assert count["kinds"]["nothing"]["after_known"] is False and count["kinds"]["nothing"]["false_after"] is None
    assert (count["kinds"]["decoy"]["false_before"], count["kinds"]["decoy"]["false_after"]) == (1, 0)
    practice = next(s for s in body["sets"] if s["id"] == "practice")
    names = sorted(r["approach"]["name"] for r in practice["rows"])
    assert names == ["Pipeline, full", "Pipeline, settings variant", "Pipeline, settings variant"]
    full = next(r for r in practice["rows"] if r["approach"]["id"] == "pipeline_full")
    assert full["config"]["prompt_version"] == "h:full"
    assert new["groups"] == 4 and new["runs"] == 12 and new["models"] == ["m-big"]
    totals = body["totals"]
    assert totals["left_out_runs"] == 1 and totals["user_data_runs"] == 1 and totals["suite_runs"] == 15 and totals["repeat_runs"] == 2


def test_settings_class():
    assert bm.settings_class(FULL) == "full" and bm.settings_class(COUNT) == "counting" and bm.settings_class(MIXED) == "mixed"
    assert bm.settings_class(None) == "counting" and bm.settings_class({"max_tests": 10}) == "counting"   # runs from before the settings existed


def test_runs_rows_carry_the_fields_the_second_console_reads(client):
    runs = {r["run_id"]: r for r in client.get("/runs").json()}
    r = runs["r-pf-c0"]
    assert r["suite_version"] == "v3_holdout" and r["counter_id"] == "r-counter-1" and r["eval_id"].startswith("e-")
    assert r["false_claims_after_holdout"] == 0 and r["detections_after_holdout"] == 0 and r["planted"] == 0 and r["cost_usd"] == 0.1
    assert runs["r-fa-c4"]["planted"] == 1 and runs["r-fa-c4"]["detections_after_holdout"] == 1
    assert "eval_id" not in runs["r-user"] and runs["r-user"]["has_files"] is True


def test_second_console_is_served_and_the_first_is_still_there(client):
    r = client.get("/console2.html")
    assert r.status_code == 200 and "/static/console2.js" in r.text and "/static/console.css" in r.text and "/static/console2.css" in r.text
    assert "/static/research/console.js" in client.get("/console.html").text, "the console address does not serve the research console"
    assert ">v1<" not in r.text and 'id="looks" href="/console-looks.html?v=2" hidden' in r.text, "the top bar still shows a version or look button"
    for name in ("console2.js", "console2.css"):
        assert client.get(f"/static/{name}").status_code == 200
    v1 = client.get("/console-v1.html")
    assert v1.status_code == 200 and "/static/console.js" in v1.text and 'href="/console2.html"' in v1.text


def test_counted_tests_of_a_run_are_found_under_its_counter_id(client):
    # the tests table holds the id a pipeline run used at the counter, as a file-loaded registry does
    client.app.state.db.tests.append({
        "id": 1, "family_id": "r-counter-1|c-0", "run_id": "r-counter-1", "case_id": "c-0", "test_index": 1, "family_seq": 1,
        "spec": {"variables": ["V1"], "direction": "positive"}, "status": "ok", "looks": 1, "repeat_of": None,
        "result": {"hurdle": 1.96, "results": [{"variable": "V1", "signed_t": 2.5}]}, "created": "2026-11-12T10:00:01+00:00"})
    body = client.get("/runs/r-pf-c0/tests").json()
    assert body["counter_id"] == "r-counter-1" and [t["id"] for t in body["tests"]] == [1]
    assert client.get("/runs/r-fa-c0/tests").json()["tests"] == []          # a free agent sends no test through the counter
    assert client.get("/runs/r-counter-1/tests").json()["tests"][0]["id"] == 1  # the counter id itself also answers
    assert client.get("/runs/r-nope/tests").status_code == 404
    # the ledger names the run folder a reader can open for the counter's id
    group = client.get("/log?kind=eval").json()["groups"][0]
    assert group["run_ids"] == ["r-counter-1"] and group["run_folders"] == {"r-counter-1": "r-pf-c0"}


def test_sweep_data_is_served_and_has_no_case_level_content(client):
    import re
    r = client.get("/static/data/sweep.json")
    assert r.status_code == 200
    data = json.loads(r.text)
    assert {"settings", "metrics", "models"} <= set(data) and len(data["settings"]) == 7
    assert {"anthropic/claude-haiku-5-5", "anthropic/claude-opus-5-5"} <= set(data["models"])
    assert {"power", "false_positive_rate", "decoy_false_claim_rate"} <= set(data["metrics"])
    for model in data["models"].values():
        assert model["arms"], "a model has no variant"
        for arm in model["arms"]:
            c = arm["counts"]
            assert 0 <= c["found_k"] <= c["found_n"] and 0 <= c["nothing_k"] <= c["nothing_n"] and 0 <= c["decoy_k"] <= c["decoy_n"]
    assert not re.search(r"c-[0-9a-f]{10}", r.text), "a case id is in the sweep data"
    assert not re.search(r'"V\d+"', r.text) and not re.search(r"\bV\d+\b", r.text), "a candidate variable name is in the sweep data"


def test_look_gallery_can_open_either_console(client):
    page = client.get("/console-looks.html").text
    assert "/console.html" in page and "/console-v1.html" in page and "?v=2" in page
    assert 'href="/console-looks.html?v=2"' in client.get("/console2.html").text
    assert 'href="/console-looks.html"' in client.get("/console-v1.html").text   # the first console's link is as it was


def test_second_console_has_home_one_runs_key_and_the_old_addresses(client):
    js = client.get("/static/console2.js").text
    # the menu: Home, Benchmark, Runs, Your data, Test counts, Search transcripts, Help
    keys = [line.split("label: '")[1].split("'")[0] for line in js.splitlines() if line.strip().startswith("{ key: '") and "label: '" in line]
    assert keys == ["Home", "Benchmark", "Runs", "Your data", "Test counts", "Search transcripts", "Help"]
    # addresses of the earlier version are redirected, so shared links keep working
    assert "parts[0] === 'groups'" in js and "parts[0] === 'group'" in js and "#/suite/" in js
    assert "Run groups" not in js and "run group" not in js
    css = client.get("/static/console2.css").text
    assert "--ap-free" in css
    # the cursor's frame is steady: only the small caret fades, while the reader is active, and never for a reader who asked for less motion
    assert "v2blink" not in css and "steps(" not in css and "selpulse" not in css and "curpulse" not in css
    assert css.count("@keyframes v2caret") == 1 and "caret-live" in css and "prefers-reduced-motion" in css
    assert "caret-live" in js and "CARET_IDLE_MS = 5000" in js and "'caret'" in js
    assert "#/runs?view=sweep" in js and "--sweep-scale" in css


def test_neon_glass_variants_are_for_the_second_console_only(client):
    import re
    looks = client.get("/static/console-looks.js").text
    v1_part, v2_part = looks.split("export const LOOKS_V2")
    ids = re.findall(r"id: '([a-z]+)', v2: true, letter: '([A-S])'", v2_part)
    assert [letter for _, letter in ids] == list("ABCDEFGHIJKLMNOPQRS") and all(i.startswith("glass") for i, _ in ids)
    # the list the first console reads is as it was: fourteen looks, none of them a variant
    v1_ids = re.findall(r"\{ id: '([a-z]+)'", v1_part)
    assert len(v1_ids) == 14 and "glass" in v1_ids and not any(i.startswith("glass") and i != "glass" for i in v1_ids)
    assert "LOOKS_V2" not in client.get("/static/console.js").text and "console-looks.js?v=16" in client.get("/static/console.js").text
    css2, css1 = client.get("/static/console2.css").text, client.get("/static/console.css").text
    assert ':root[data-look^="glass"]' in css2 and all(f'[data-look="{i}"]' in css2 and i not in css1 for i, _ in ids)
    # the web fonts are linked on the second console's page only
    assert "fonts.googleapis.com/css2?" in client.get("/console2.html").text and "display=swap" in client.get("/console2.html").text
    assert "fonts.googleapis.com" not in client.get("/console-v1.html").text
    gallery = client.get("/console-looks.html").text
    assert "set=glass" in gallery and "set=sharp" in gallery and "LOOKS_V2" in gallery and "Ten Neon Glass variants" in gallery
