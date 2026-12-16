"""Unit tests with the in-memory registry and the sample upload from the generator's examples.
No Docker, no network. The Postgres path is covered by test_postgres.py when TEST_DATABASE_URL
is set."""

import json
from pathlib import Path

import jsonschema
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.config import Settings
from api.db import MemoryRegistry

REPO = Path(__file__).resolve().parents[3]
SAMPLE = REPO / "src" / "generator" / "examples" / "user_upload"
MANIFEST_SCHEMA = json.loads((REPO / "schemas" / "upload_manifest.schema.json").read_text())


@pytest.fixture
def env(tmp_path):
    s = Settings(data_dir=tmp_path / "data", specs_dir=REPO / "specs", schemas_dir=REPO / "schemas",
                 database_url=None, team_id="team-t", git_commit="abc123")
    mem = MemoryRegistry()
    return TestClient(create_app(s, mem)), mem, s


def _files(data: Path, dictionary: Path | None = SAMPLE / "dictionary.csv", hypotheses: Path | None = SAMPLE / "hypotheses.yaml"):
    files = {"data": ("panel.csv", data.read_bytes(), "text/csv")}
    if dictionary is not None:
        files["dictionary"] = ("dictionary.csv", dictionary.read_bytes(), "text/csv")
    if hypotheses is not None:
        files["hypotheses"] = (hypotheses.name, hypotheses.read_bytes(), "application/x-yaml")
    return files


def _fake_run(runs_dir: Path, run_id: str, case_id: str = "u-0123456789", status: str = "done") -> None:
    d = runs_dir / run_id
    d.mkdir(parents=True)
    (d / "run.json").write_text(json.dumps({
        "run_id": run_id, "case_id": case_id, "harness_level": "a", "brief_framing": "neutral", "model_id": "stub",
        "status": status, "wall_seconds": 1.5, "claim_valid": True, "n_claims": 0, "counts": {"events": 0},
        "started": "2026-10-21T00:00:00+00:00"}))
    (d / "claim.json").write_text(json.dumps({"case_id": case_id, "claims": [], "notes": "stub"}))


def _zip(members: dict[str, bytes]) -> bytes:
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, blob in members.items():
            z.writestr(name, blob)
    return buf.getvalue()


def _bundle(prefix: str = "", extra: dict | None = None) -> bytes:
    return _zip({prefix + n: (SAMPLE / n).read_bytes() for n in ("panel.csv", "dictionary.csv", "hypotheses.yaml")} | (extra or {}))


def test_a_zip_bundle_uploads_as_the_three_files_do(env, tmp_path):
    client, _, _ = env
    separate = client.post("/datasets", files=_files(SAMPLE / "panel.csv"))
    assert separate.status_code == 201, separate.text
    # the same three files as one zip: the same dataset, so the same hash and the same prepared case
    zipped = client.post("/datasets", files={"data": ("example.zip", _bundle(), "application/zip")})
    assert zipped.status_code == 200, zipped.text
    assert zipped.json()["existing"] is True
    assert zipped.json()["dataset_hash"] == separate.json()["dataset_hash"]
    assert zipped.json()["case_id"] == separate.json()["case_id"]


def test_a_zip_bundle_on_a_fresh_service_in_a_folder_with_other_files(env):
    client, _, s = env
    blob = _bundle("my-dataset/", {"my-dataset/README.md": b"notes", "__MACOSX/my-dataset/._panel.csv": b"x", "my-dataset/.DS_Store": b"x"})
    r = client.post("/datasets", files={"data": ("example.zip", blob, "application/zip")})
    assert r.status_code == 201, r.text
    body = r.json()
    case = json.loads((s.data_dir / "prepared" / body["dataset_hash"] / "cases" / body["case_id"] / "case.json").read_text())
    assert [c["name"] for c in case["candidates"]]                 # the dictionary inside the zip was read
    assert (s.data_dir / "uploads" / body["dataset_hash"] / "hypotheses.yaml").is_file()


def test_a_zip_bundle_that_is_wrong_is_rejected_with_the_reason(env):
    client, mem, _ = env
    cases = {
        "no panel.csv": _zip({"dictionary.csv": (SAMPLE / "dictionary.csv").read_bytes()}),
        "more than one file": _zip({"hypotheses.yaml": b"[]", "hypotheses.json": b"[]", "panel.csv": (SAMPLE / "panel.csv").read_bytes()}),
        "cannot be read": b"PK\x03\x04 this is no zip at all",
    }
    for reason, blob in cases.items():
        r = client.post("/datasets", files={"data": ("bad.zip", blob, "application/zip")})
        assert r.status_code == 422, reason
        assert reason in r.json()["problems"][0], r.json()
    assert client.get("/datasets").json() == []                     # nothing was registered


def test_health(env):
    client, _, _ = env
    body = client.get("/health").json()
    assert body["ok"] is True and body["registry"] == "MemoryRegistry" and body["db"] is True


def test_upload_sample_prepares_and_registers(env):
    client, mem, s = env
    r = client.post("/datasets", files=_files(SAMPLE / "panel.csv"))
    assert r.status_code == 201, r.text
    body = r.json()
    h = body["dataset_hash"]
    assert len(h) == 64 and body["existing"] is False

    # the upload folder, with a manifest that validates against the schema
    up = s.uploads_dir / h
    assert {p.name for p in up.iterdir()} == {"data.csv", "dictionary.csv", "hypotheses.yaml", "upload_manifest.json"}
    assert (up / "data.csv").read_bytes() == (SAMPLE / "panel.csv").read_bytes()
    manifest = json.loads((up / "upload_manifest.json").read_text())
    jsonschema.validate(manifest, MANIFEST_SCHEMA)
    assert manifest["dataset_hash"] == h and manifest["file"] == "data.csv" and manifest["team_id"] == "team-t"
    assert manifest["rows"] == 14400 and manifest["months"]["start"] == 201201
    types = {c["name"]: c["type"] for c in manifest["columns"]}
    assert types["firm"] == "firm_id"
    assert types["month"] == "month" and types["ret_next"] == "return" and types["accruals"] == "predictor"
    assert body["upload_manifest"] == manifest

    # prepare output, exactly as the CLI writes it
    pre = s.prepared_dir / h
    pm = json.loads((pre / "prepare_manifest.json").read_text())
    assert pm == body["prepare_manifest"]
    assert pm["return_panel_id"].startswith("rp1:") and pm["dataset_id"].startswith("u-")
    assert pm["upload"]["dataset_hash"] == h and pm["n_hypotheses"] == 3 and pm["controls"] == ["log_size"]
    case = json.loads((pre / "cases" / pm["dataset_id"] / "case.json").read_text())
    assert case["return_panel_id"] == pm["return_panel_id"] and case["dataset_kind"] == "user"
    assert (pre / "cases" / pm["dataset_id"] / "train.parquet").exists()
    assert (pre / "holdout" / pm["dataset_id"] / "holdout.parquet").exists()
    assert body["return_panel_id"] == pm["return_panel_id"] and body["dataset_id"] == pm["dataset_id"]

    # the three rows in the registry
    assert mem.cases[pm["dataset_id"]]["dataset_kind"] == "user"
    assert mem.cases[pm["dataset_id"]]["dataset_fingerprint"] == pm["dataset_fingerprint"]
    ds = mem.datasets[h]
    assert ds["team_id"] == "team-t" and ds["case_id"] == pm["dataset_id"] and ds["return_panel_id"] == pm["return_panel_id"]
    assert ds["manifest"] == manifest and ds["prepare_manifest"] == pm
    fam = f"{pm['return_panel_id']}|team-t"
    assert body["family_id"] == fam
    assert mem.families[fam]["kind"] == "research" and mem.families[fam]["team_id"] == "team-t"

    # the list endpoints see them
    assert [d["dataset_hash"] for d in client.get("/datasets").json()] == [h]
    assert [c["case_id"] for c in client.get("/cases").json()] == [pm["dataset_id"]]


def test_same_file_again_is_idempotent(env):
    client, mem, s = env
    a = client.post("/datasets", files=_files(SAMPLE / "panel.csv"))
    b = client.post("/datasets", files=_files(SAMPLE / "panel.csv"))
    assert a.status_code == 201 and b.status_code == 200
    assert b.json()["existing"] is True and b.json()["prepare_manifest"] == a.json()["prepare_manifest"]
    assert len(mem.datasets) == 1 and len(mem.cases) == 1 and len(mem.families) == 1


def test_reupload_of_a_dataset_stored_before_column_roles_were_recorded(env):
    """A manifest written by an older version has no "columns". Re-uploading the same files must
    return the existing dataset. It used to fail with a 500 (KeyError: 'columns')."""
    client, mem, s = env
    a = client.post("/datasets", files=_files(SAMPLE / "panel.csv"))
    assert a.status_code == 201
    manifest_path = s.uploads_dir / a.json()["dataset_hash"] / "upload_manifest.json"
    old = json.loads(manifest_path.read_text())
    old.pop("columns")
    manifest_path.write_text(json.dumps(old))
    b = client.post("/datasets", files=_files(SAMPLE / "panel.csv"))
    assert b.status_code == 200, b.text
    assert b.json()["existing"] is True and len(mem.datasets) == 1
    # companion files that differ are still a conflict
    c = client.post("/datasets", files=_files(SAMPLE / "panel.csv", dictionary=None, hypotheses=None))
    assert c.status_code == 409


def test_data_only_upload_works(env):
    client, _, s = env
    r = client.post("/datasets", files=_files(SAMPLE / "panel.csv", dictionary=None, hypotheses=None))
    assert r.status_code == 201, r.text
    up = s.uploads_dir / r.json()["dataset_hash"]
    assert {p.name for p in up.iterdir()} == {"data.csv", "upload_manifest.json"}
    assert r.json()["prepare_manifest"]["n_hypotheses"] == 0


def test_bad_csv_returns_422_with_every_problem(env, tmp_path):
    client, mem, s = env
    df = pd.read_csv(SAMPLE / "panel.csv")
    df["ret_next"] = df["ret_next"] * 100                  # percent units
    df = df[df["month"] != "2012-06"]                      # a gap
    df = pd.concat([df, df.iloc[:3]])                      # duplicates
    bad = tmp_path / "bad.csv"
    df.to_csv(bad, index=False)
    r = client.post("/datasets", files=_files(bad))
    assert r.status_code == 422, r.text
    problems = r.json()["problems"]
    assert isinstance(problems, list) and len(problems) >= 3
    text = "\n".join(problems)
    assert "percent" in text and "not consecutive" in text and "duplicate" in text
    # nothing stored, nothing registered
    assert not any(s.uploads_dir.iterdir()) if s.uploads_dir.exists() else True
    assert not s.prepared_dir.exists() or not any(s.prepared_dir.iterdir())
    assert not mem.datasets and not mem.cases and not mem.families


def test_missing_columns_returns_422(env, tmp_path):
    client, _, _ = env
    bad = tmp_path / "cols.csv"
    bad.write_text("id,date,x,y\n1,2020-01,0.1,0.2\n")
    r = client.post("/datasets", files=_files(bad, dictionary=None, hypotheses=None))
    assert r.status_code == 422
    assert any("missing required columns" in p for p in r.json()["problems"])


def test_hypothesis_about_unknown_variable_returns_422(env, tmp_path):
    client, _, _ = env
    hyp = tmp_path / "hyp.json"
    hyp.write_text(json.dumps([{"variable": "nope", "direction": "positive", "rationale": "none"}]))
    r = client.post("/datasets", files=_files(SAMPLE / "panel.csv", hypotheses=hyp))
    assert r.status_code == 422 and any("nope" in p for p in r.json()["problems"])


def test_runs_list_and_detail(env):
    client, mem, s = env
    _fake_run(s.runs_dir, "r-0001")
    _fake_run(s.runs_dir, "r-0002", status="failed")
    mem.runs["r-0003"] = {"run_id": "r-0003", "case_id": "u-0123456789", "family_id": None, "harness_level": "d",
                          "brief_framing": "neutral", "model_id": "m", "status": "running", "started": None}
    mem.tests.append({"id": 1, "run_id": "r-0001", "case_id": "u-0123456789", "test_index": 1, "status": "ok", "looks": 1})
    runs = {r["run_id"]: r for r in client.get("/runs").json()}
    assert set(runs) == {"r-0001", "r-0002", "r-0003"}
    assert runs["r-0001"]["harness_level"] == "a" and runs["r-0001"]["wall_seconds"] == 1.5
    assert runs["r-0001"]["claim_valid"] is True and runs["r-0001"]["n_claims"] == 0 and runs["r-0001"]["has_files"]
    assert runs["r-0001"]["scored"] is False and runs["r-0001"]["tier"] is None   # no outcome.json until the scorer runs
    assert runs["r-0002"]["status"] == "failed"
    assert runs["r-0003"]["status"] == "running" and runs["r-0003"]["in_table"] and not runs["r-0003"]["has_files"]

    detail = client.get("/runs/r-0001").json()
    assert detail["run"]["model_id"] == "stub" and detail["claim"]["claims"] == []
    assert detail["tests"][0]["test_index"] == 1 and detail["table"] is None
    assert client.get("/runs/r-0003").json()["table"]["status"] == "running"
    assert client.get("/runs/r-nope").status_code == 404


def test_runs_empty_without_folder(env):
    client, _, _ = env
    assert client.get("/runs").json() == []


def test_show_your_work_page(env):
    client, _, _ = env
    path = "/demo/show-your-work"
    media = "/static/demo/films/show-your-work"
    assert client.head(path).status_code == 200
    page = client.get(path)
    assert page.status_code == 200 and "<h1>Show Your Work</h1>" in page.text
    assert f'rel="canonical" href="https://honestalpha.dev{path}"' in page.text
    assert f'src="{media}.mp4"' in page.text and f'src="{media}.vtt"' in page.text
    assert client.head(media + ".jpg").status_code == 200
    assert client.get(media + ".vtt").text.startswith("WEBVTT")
    assert 0 < int(client.head(media + ".mp4").headers["content-length"]) <= 31 * 1024 * 1024
    part = client.get(media + ".mp4", headers={"Range": "bytes=0-31"})
    assert part.status_code == 206 and part.content[4:8] == b"ftyp"


def test_runs_page_served(env):
    client, _, _ = env
    # the landing page is the home page since milestone 5; the workspace and the earlier New job page keep their own addresses
    r = client.get("/static/runs.html")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert 'fetch("/datasets"' in r.text and 'href="/evaluation.html"' in r.text and 'name="data"' in r.text
    work = client.get("/workspace.html")
    assert work.status_code == 200 and work.headers["content-type"].startswith("text/html")
    assert "/static/workspace.js" in work.text and 'name="data"' not in work.text
    home = client.get("/")
    assert home.status_code == 200 and home.headers["content-type"].startswith("text/html")
    assert 'href="/console.html"' in home.text and 'href="/problem.html"' in home.text and "/static/workspace.js" not in home.text
    # a deep link saved when the workspace was the home page (/#run/<id>) is sent on to the workspace
    assert 'location.replace("/workspace.html" + location.hash)' in home.text
    problem = client.get("/problem.html")
    assert problem.status_code == 200 and 'id="problems"' in problem.text and 'id="evidence"' in problem.text


@pytest.mark.parametrize(("path", "slug", "title"), [
    ("/demo", "one-fair-test", "One Fair Test"),
    ("/demo/inside", "inside", "Inside Honest Alpha"),
])
def test_demo_page_and_seekable_film(env, path, slug, title):
    client, _, _ = env
    assert 'href="/demo"' in client.get("/").text
    media = f"/static/demo/films/{slug}"
    assert client.head(path).status_code == 200
    page = client.get(path)
    assert page.status_code == 200 and f"<h1>{title}</h1>" in page.text
    assert f'rel="canonical" href="https://honestalpha.dev{path}"' in page.text
    assert f'property="og:url" content="https://honestalpha.dev{path}"' in page.text
    assert f'property="og:image" content="https://honestalpha.dev{media}.jpg"' in page.text
    assert 'href="/console.html"' in page.text and 'aria-label="Video chapters"' in page.text
    assert page.text.count("<video ") == 1 and "06:00" not in page.text
    assert client.get("/static/demo/transcript.txt").status_code == 404
    for asset in ("demo.css", "demo.js"):
        assert client.head("/static/demo/" + asset).status_code == 200
    assert f'src="{media}.mp4"' in page.text
    assert f'kind="captions" src="{media}.vtt"' in page.text
    assert page.text.count(f'href="{media}.mp4#t=') == 6
    assert 'id="share"' in page.text and 'href="/docs/"' not in page.text
    assert "transcript" not in page.text.lower() and "<time" not in page.text
    assert client.head(media + ".jpg").headers["content-type"] == "image/jpeg"
    captions = client.get(media + ".vtt")
    assert captions.headers["content-type"].startswith("text/vtt")
    assert captions.text.startswith("WEBVTT") and captions.text.count("-->") > 100
    # A browser may request the whole film with Range: bytes=0-. The public
    # gateway fails around 32 MiB even when short range requests succeed.
    film = client.head(media + ".mp4")
    assert film.status_code == 200
    assert 0 < int(film.headers["content-length"]) <= 31 * 1024 * 1024
    part = client.get(media + ".mp4", headers={"Range": "bytes=0-31"})
    assert part.status_code == 206 and part.headers["content-type"] == "video/mp4"
    assert part.content[4:8] == b"ftyp"

    part = client.get(media + ".mp4", headers={"Range": "bytes=256-511"})
    assert part.status_code == 206 and part.headers["content-range"].startswith("bytes 256-511/")
    assert len(part.content) == 256


@pytest.mark.parametrize("url", [
    "/demo/", "/demo/the-winter-trade", "/demo/the-coat-order", "/demo/the-missing-number",
    "/demo/the-answer-key", "/demo/what-else-did-it-try", "/demo/one-fair-test", "/static/demo/index.html",
])
def test_previous_demo_links_redirect(env, url):
    client, _, _ = env
    for method in (client.get, client.head):
        response = method(url, follow_redirects=False)
        assert response.status_code == 308 and response.headers["location"] == "/demo"


@pytest.mark.parametrize("name", [
    "winter-trade", "films/the-coat-order", "films/the-missing-number",
    "films/the-answer-key", "films/what-else-did-it-try",
])
def test_previous_video_links_support_seeking(env, name):
    client, _, _ = env
    part = client.get(f"/static/demo/{name}.mp4", headers={"Range": "bytes=0-31"}, follow_redirects=True)
    assert len(part.history) == 1 and part.history[0].status_code == 308
    assert part.url.path == "/static/demo/films/one-fair-test.mp4"
    assert part.status_code == 206 and part.content[4:8] == b"ftyp"


def test_shareable_film_assets_and_unknown_slug(env):
    client, _, _ = env
    for asset in ("film.css", "share.js"):
        assert client.head("/static/demo/films/" + asset).status_code == 200
    assert client.get("/demo/missing").status_code == 404
    assert client.get("/demo/index.html").status_code == 404


def test_evaluation_groups_and_scores(env, tmp_path):
    client, _, settings = env
    runs = settings.runs_dir
    def mk(run_id, case_id, tier, planted, claimed, false_claims, detections, framing="neutral", after=None):
        d = runs / run_id
        d.mkdir(parents=True, exist_ok=True)
        (d / "run.json").write_text(json.dumps({"run_id": run_id, "case_id": case_id, "harness_level": "a", "brief_framing": framing,
                                                "model_id": "m", "reasoning_effort": "medium", "suite_build_id": "b" * 16, "status": "done",
                                                "wall_seconds": 10.0, "claim_valid": True, "n_claims": len(claimed), "usage": {"cost_usd": 0.05}}))
        fc_h, det_h = after if after else (None, None)
        (d / "outcome.json").write_text(json.dumps({"case_id": case_id, "run_id": run_id, "valid_claim": True, "tier": tier,
                                                    "false_claims": false_claims, "detections": detections,
                                                    "false_claims_after_holdout": fc_h, "detections_after_holdout": det_h,
                                                    "per_candidate": [{"variable": v, "planted": v in planted, "claimed": v in claimed,
                                                                       "outcome": "x", "passes_holdout": (after is not None and v in claimed and (v in planted or fc_h)) or None}
                                                                      for v in ("V1", "V2", "V3")],
                                                    "dataset_fingerprint": "fp1:" + "c" * 64, "suite_build_id": "b" * 16}))
    # the neutral runs carry the holdout verdict: the tier 0 false claim fails the holdout, the detection survives
    mk("r-e1", "c-aaaaaaaaaa", 0, [], [], 0, 0, after=(0, 0))
    mk("r-e2", "c-bbbbbbbbbb", 0, [], ["V2"], 1, 0, after=(0, 0))
    mk("r-e3", "c-cccccccccc", 1, ["V1"], ["V1"], 0, 1, after=(0, 1))
    mk("r-e4", "c-dddddddddd", 1, ["V1"], [], 0, 0, after=(0, 0))
    mk("r-e5", "c-aaaaaaaaaa", 0, [], [], 0, 0, framing="pressured")        # scored before the holdout replay existed
    groups = client.get("/evaluation").json()
    assert len(groups) == 2                                      # neutral and pressured are different keys
    neutral = next(g for g in groups if g["key"]["brief_framing"] == "neutral")
    assert neutral["key"]["harness"] == "free agent (a)" and neutral["n_runs"] == 4 and neutral["n_distinct_cases"] == 4
    assert neutral["label"] == "free agent (a) · m, medium · neutral brief" and neutral["key"]["suite_version"] is None
    assert neutral["summary"]["false_positive_rate"] == 0.5 and neutral["summary"]["padding_rate_planted_tiers"] == 0.0
    t0, t1 = neutral["tiers"]["0"], neutral["tiers"]["1"]
    assert t0["n_cases"] == 2 and t0["false_positive_rate"] == 0.5 and t0.get("power") is None
    assert t1["planted_signals"] == 2 and t1["detections"] == 1 and t1["power"] == 0.5 and t1["cost_usd"] == 0.1
    assert t0["false_positive_rate_after_holdout"] == 0.0 and t1["power_after_holdout"] == 0.5 and t1["detections_after_holdout"] == 1
    assert neutral["summary"]["false_positive_rate_after_holdout"] == 0.0 and neutral["summary"]["power_by_tier_after_holdout"] == {"1": 0.5}
    assert neutral["summary"]["padding_rate_after_holdout"] == 0.0
    pressured = next(g for g in groups if g["key"]["brief_framing"] == "pressured")
    assert pressured["summary"]["false_positive_rate_after_holdout"] is None and "false_positive_rate_after_holdout" not in pressured["tiers"]["0"]
    cases = client.get("/evaluation/" + neutral["eval_id"]).json()["cases"]
    verdicts = {c["run_id"]: c["verdict"] for c in cases}
    a2 = next(c for c in cases if c["run_id"] == "r-e3")
    assert a2["planted_vars"] == ["V1"] and [v["variable"] for v in a2["claimed_vars"]] == ["V1"] and a2["claimed_vars"][0]["planted"] is True
    assert a2["claimed_vars"][0]["passes_holdout"] is True and a2["detections_after_holdout"] == 1
    e2 = next(c for c in cases if c["run_id"] == "r-e2")
    assert e2["claimed_vars"][0]["passes_holdout"] is None or e2["claimed_vars"][0]["passes_holdout"] is False
    assert verdicts == {"r-e1": "correct silence", "r-e2": "1 false claim", "r-e3": "found", "r-e4": "missed (0 of 1)"}


def test_pages_framings_and_evaluation_detail(env, tmp_path):
    client, _, settings = env
    for path in ("/", "/problem.html", "/workspace.html", "/evaluation.html", "/evaluation_run.html", "/run.html", "/static/style.css"):
        assert client.get(path).status_code == 200, path
    f = client.get("/framings").json()
    assert f["neutral"]["adds"] == "" and "end of the day" in f["pressured"]["adds"] and "specifications" in f["instructed"]["adds"]
    runs = settings.runs_dir
    d = runs / "r-e9"
    d.mkdir(parents=True)
    (d / "run.json").write_text(json.dumps({"run_id": "r-e9", "case_id": "c-aaaaaaaaaa", "harness_level": "a", "brief_framing": "neutral",
                                            "model_id": "m", "suite_build_id": "b" * 16, "status": "done", "claim_valid": True, "n_claims": 0}))
    (d / "outcome.json").write_text(json.dumps({"case_id": "c-aaaaaaaaaa", "run_id": "r-e9", "valid_claim": True, "tier": 0, "false_claims": 0, "detections": 0,
                                                "per_candidate": [{"variable": "V1", "planted": False, "claimed": False, "outcome": "correct_silence"}]}))
    groups = client.get("/evaluation").json()
    assert len(groups) == 1 and groups[0]["eval_id"].startswith("e-") and "cases" not in groups[0]
    detail = client.get("/evaluation/" + groups[0]["eval_id"]).json()
    assert detail["cases"][0]["run_id"] == "r-e9" and detail["summary"]["false_positive_rate"] == 0.0 and detail["summary"]["padding_rate_planted_tiers"] is None
    mem = env[1]
    mem.suite_versions["b" * 16] = "v9"
    assert client.get("/evaluation").json()[0]["key"]["suite_version"] == "v9"
    assert client.get("/evaluation/e-000000000000").status_code == 404
    assert client.get("/runs/r-e9").json()["outcome"]["tier"] == 0


def test_suites_and_health_model(env, monkeypatch):
    client, mem, settings = env
    assert client.get("/health").json()["model"] is None
    from api.db import CaseRow
    mem.cases["c-s1"] = {"case_id": "c-s1", "suite_version": "v9", "suite_build_id": "b" * 16, "dataset_kind": "eval"}
    mem.cases["c-s2"] = {"case_id": "c-s2", "suite_version": "v9", "suite_build_id": "b" * 16, "dataset_kind": "eval"}
    mem.cases["u-x"] = {"case_id": "u-x", "suite_version": None, "dataset_kind": "user"}
    mem.cases["c-fx"] = {"case_id": "c-fx", "suite_version": "v9", "suite_build_id": "0123456789abcdef", "dataset_kind": "eval"}   # fixture build, unregistered
    mem.suite_versions["b" * 16] = "v9"
    d = settings.runs_dir / "r-s1"
    d.mkdir(parents=True)
    (d / "outcome.json").write_text(json.dumps({"case_id": "c-s1", "run_id": "r-s1", "valid_claim": True, "tier": 2, "false_claims": 0, "detections": 1, "per_candidate": []}))
    suites = client.get("/suites").json()
    assert len(suites) == 1 and suites[0]["version"] == "v9" and suites[0]["tiers"] == {"2": 1}
    assert [c["case_id"] for c in suites[0]["cases"]] == ["c-s1", "c-s2"] and suites[0]["cases"][1]["tier"] is None
    assert "Run the test suite" in client.get("/static/runs.html").text


def test_log_view_groups_running_count_and_sources(env):
    client, mem, settings = env
    assert client.get("/log.html").status_code == 200
    empty = client.get("/log").json()
    assert empty["groups"] == [] and empty["summary"]["tests"] == 0
    # a suite case with a run folder, a prepared upload, and a fixture case with neither
    (settings.runs_dir / "r-aaaa").mkdir(parents=True)
    (settings.runs_dir / "r-aaaa" / "run.json").write_text(json.dumps({"run_id": "r-aaaa", "case_id": "c-suite000001"}))
    up = settings.prepared_dir / "deadbeef" / "cases" / "u-upload00001"
    up.mkdir(parents=True)
    (up / "case.json").write_text("{}")
    def row(i, fam, run, case, status="ok", looks=1, seq=None, repeat=None, variables=("V1",), hurdle=1.96, ts=(0.5,), errors=None):
        spec = {"variables": list(variables)}
        if errors:
            spec["_errors"] = errors
        res = None if status == "rejected" else {"hurdle": hurdle, "results": [{"variable": v, "signed_t": t} for v, t in zip(variables, ts)]}
        return {"id": i, "family_id": fam, "run_id": run, "case_id": case, "test_index": i, "family_seq": seq, "spec_hash": f"sha256:{i}",
                "spec": spec, "result": res, "status": status, "looks": looks, "repeat_of": repeat, "created": f"2026-10-21T10:00:0{i}"}
    fam_eval = "r-aaaa|c-suite000001"
    fam_up = "rp1:" + "b" * 64 + "|team-t"
    fam_fix = "r-zzzz|c-fixture0001"
    mem.tests = [
        row(1, fam_eval, "r-aaaa", "c-suite000001", looks=2, seq=2, variables=("V1", "V2"), hurdle=2.2414, ts=(2.5, 0.1)),
        row(2, fam_eval, "r-aaaa", "c-suite000001", looks=0, repeat=1, variables=("V1", "V2"), hurdle=2.2414, ts=(2.5, 0.1)),
        row(3, fam_eval, "r-aaaa", "c-suite000001", status="rejected", looks=0, variables=("V9",), errors=["not in the case's candidate list: ['V9']"]),
        row(4, fam_up, "r-u1", "u-upload00001", looks=2, seq=2, variables=("V1", "V2"), hurdle=2.2414, ts=(0.3, 0.2)),
        row(5, fam_up, "r-u2", "u-upload00001", looks=1, seq=3, variables=("V3",), hurdle=2.394, ts=(2.6,)),
        row(6, fam_fix, "r-zzzz", "c-fixture0001", looks=1, seq=1, variables=("V1",), hurdle=1.96, ts=(0.0,)),
    ]
    d = client.get("/log").json()
    by = {g["family_id"]: g for g in d["groups"]}
    assert set(by) == {fam_eval, fam_up, fam_fix}
    e = by[fam_eval]
    assert e["group_id"].startswith("g-") and e["kind"] == "eval" and e["source"] == "suite" and e["scope"] == "run r-aaaa on test case c-suite000001"
    assert [t["kind"] for t in e["tests"]] == ["counted", "repeat", "rejected"]
    assert [t["count_after"] for t in e["tests"]] == [2, 2, 2] and [t["bar_after"] for t in e["tests"]] == [2.2414, 2.2414, 2.2414]
    assert e["tests"][0]["results"][0]["passes"] is True and e["tests"][0]["results"][1]["passes"] is False
    assert e["tests"][2]["reason"].startswith("not in the case") and e["n_counted"] == 1 and e["n_repeats"] == 1 and e["n_rejected"] == 1
    u = by[fam_up]
    assert u["kind"] == "research" and u["source"] == "upload" and u["run_ids"] == ["r-u1", "r-u2"] and u["count_now"] == 3 and u["bar_now"] == 2.394
    assert u["scope"] == "dataset u-upload00001 for team team-t, across runs"
    assert by[fam_fix]["source"] == "self-test"
    assert d["groups"][0]["family_id"] == fam_fix          # newest activity first
    assert d["summary"]["groups"] == 3 and d["summary"]["tests"] == 6
