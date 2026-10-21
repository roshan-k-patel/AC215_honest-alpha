"""Unit tests with the in-memory log and a synthetic case. The Postgres path is covered by
test_postgres.py when TEST_DATABASE_URL is set."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from generator.stats import bonferroni_hurdle, long_short
from generator.synthetic import make_synthetic_panel

from test_interface.app import create_app
from test_interface.config import Settings
from test_interface.log import MemoryLog

REPO = Path(__file__).resolve().parents[3]
CLAIM_SCHEMA = json.loads((REPO / "schemas" / "claim.schema.json").read_text())


def _case(root: Path, case_id: str, kind: str = "eval", seed: int = 3, return_panel_id: str | None = None):
    p = make_synthetic_panel(np.random.default_rng(seed), n_firms=120, n_months=60, n_signals=3, start=200001)
    df = p.rename(columns={"S01": "V1", "S02": "V2", "S03": "V3", "Size": "size_ctl"})[["permno", "month", "V1", "V2", "V3", "size_ctl", "ret_next"]]
    train = df[df["month"] <= 200312]
    d = root / case_id
    d.mkdir(parents=True)
    train.to_parquet(d / "train.parquet", index=False)
    meta = {"case_id": case_id, "dataset_fingerprint": "fp1:" + ("a" * 63 + case_id[-1]).ljust(64, "0")[:64],
            "train_months": {"start": 200001, "end": 200312, "n": 48}, "columns": list(train.columns),
            "candidates": [{"variable": v, "definition": v} for v in ("V1", "V2", "V3")],
            "controls": [{"variable": "size_ctl", "definition": "size"}], "claim_schema": CLAIM_SCHEMA}
    if kind == "eval":
        meta |= {"suite_version": "v1", "suite_build_id": "0123456789abcdef"}
    else:
        meta |= {"dataset_kind": "user", "prepare_version": "1", "return_panel_id": return_panel_id}
    (d / "case.json").write_text(json.dumps(meta))
    return train


@pytest.fixture
def env(tmp_path):
    root = tmp_path / "cases"
    train = _case(root, "c-0000000001")
    _case(root, "u-0000000001", kind="user", seed=5, return_panel_id="rp1:" + "b" * 64)
    _case(root, "u-0000000002", kind="user", seed=5, return_panel_id="rp1:" + "b" * 64)   # same returns, re-upload
    s = Settings(case_roots=(root,), schemas_dir=REPO / "schemas", database_url=None, team_id="team-t", max_looks_per_run=6)
    mem = MemoryLog()
    return TestClient(create_app(s, mem)), mem, train


def _spec(case="c-0000000001", run="r-aaaa", variables=("V1",), direction="positive", **test):
    return {"run_id": run, "case_id": case, "variables": list(variables), "direction": direction,
            "test": {"kind": "decile_long_short", **test}}


def test_health_and_cases(env):
    client, _, _ = env
    assert client.get("/health").json()["ok"] is True
    ids = {c["case_id"] for c in client.get("/cases").json()}
    assert ids == {"c-0000000001", "u-0000000001", "u-0000000002"}


def test_known_t_matches_generator_statistic(env):
    client, _, train = env
    r = client.post("/tests", json=_spec()).json()
    ls = long_short(train["month"].to_numpy(), train["V1"].to_numpy(), train["ret_next"].to_numpy(), 10)
    assert r["results"][0]["t_stat"] == pytest.approx(ls.t, rel=1e-9)
    assert r["results"][0]["n_months"] == ls.n_months
    assert r["looks_this_call"] == 1 and r["looks_so_far"] == 1 and r["hurdle"] == pytest.approx(1.96, abs=0.005)
    assert r["family_id"] == "r-aaaa|c-0000000001" and r["test_index"] == 1
    assert r["spec_hash"].startswith("sha256:")


def test_count_hurdle_and_repeat(env):
    client, mem, _ = env
    a = client.post("/tests", json=_spec(variables=("V1", "V2"))).json()            # two looks
    assert a["looks_this_call"] == 2 and a["looks_so_far"] == 2
    assert a["hurdle"] == pytest.approx(bonferroni_hurdle(2), abs=1e-4)
    b = client.post("/tests", json=_spec(variables=("V3",))).json()                  # a third
    assert b["looks_so_far"] == 3 and b["test_index"] == 2
    c = client.post("/tests", json=_spec(variables=("V2", "V1"))).json()            # identical set, other order: repeat
    assert c["repeat_of"] is not None and c["looks_this_call"] == 0 and c["looks_so_far"] == 3 and c["test_index"] == 3
    assert c["spec_hash"] == a["spec_hash"] and c["results"] == [dict(x, passes_hurdle=x["signed_t"] > c["hurdle"]) for x in a["results"]]
    d = client.post("/tests", json=_spec(variables=("V1",), run="r-bbbb")).json()   # another run on an eval case: new family
    assert d["family_id"] == "r-bbbb|c-0000000001" and d["looks_so_far"] == 1
    assert [r.status for r in mem.rows] == ["ok"] * 4 and [r.looks for r in mem.rows] == [2, 1, 0, 1]


def test_direction_and_signed_t(env):
    client, _, _ = env
    pos = client.post("/tests", json=_spec(direction="positive")).json()["results"][0]
    neg = client.post("/tests", json=_spec(direction="negative", run="r-cccc")).json()["results"][0]
    assert neg["t_stat"] == pos["t_stat"] and neg["signed_t"] == -pos["signed_t"]


def test_user_dataset_family_spans_runs_and_reuploads(env):
    client, _, _ = env
    a = client.post("/tests", json=_spec(case="u-0000000001", run="r-1")).json()
    b = client.post("/tests", json=_spec(case="u-0000000002", run="r-2", variables=("V2",))).json()
    assert a["family_id"] == b["family_id"] == "rp1:" + "b" * 64 + "|team-t"
    assert b["looks_so_far"] == 2 and b["test_index"] == 1
    fam = client.get(f"/families/{a['family_id']}").json()
    assert fam["looks_so_far"] == 2 and fam["holdout_cap"] == 3


def test_rejections_are_logged_and_uncounted(env):
    client, mem, _ = env
    for bad, msg in [
        (_spec(variables=("V9",)), "candidate list"),
        (_spec(start=199901), "outside the training months"),
        (_spec(end=200406), "outside the training months"),
        (_spec(n_groups=50), "n_groups"),
        (_spec(weighting="value"), "size column"),
        (_spec(controls=["momentum"]), "controls must be empty"),
        (_spec(controls=["size_ctl"]), "controls must be empty"),       # even the case's own control set
        (_spec(start=200005, end=200005), "fewer than 2 months"),
        ({"run_id": "r-x", "case_id": "c-0000000001", "variables": [], "direction": "positive", "test": {"kind": "decile_long_short"}}, "schema"),
        (_spec(case="c-nope"), "unknown case"),
    ]:
        r = client.post("/tests", json=bad)
        assert r.status_code == 422 and msg in " ".join(r.json()["errors"]), (bad, r.json())
    logged = [r for r in mem.rows if r.status == "rejected"]
    assert len(logged) == 9 and all(r.looks == 0 and r.family_seq is None for r in logged)   # the unknown case cannot be logged
    ok = client.post("/tests", json=_spec(controls=[])).json()
    assert ok["looks_so_far"] == 1


def test_controls_cannot_inflate_the_count(env):
    # Controls are not applied at MS2, so "the same test with controls" would be an identical t
    # under a new spec_hash. It is rejected, logged and uncounted; the count stays at one look.
    client, mem, _ = env
    first = client.post("/tests", json=_spec()).json()
    r = client.post("/tests", json=_spec(controls=["size_ctl"]))
    assert r.status_code == 422 and r.json()["counted"] is False
    again = client.post("/tests", json=_spec()).json()
    assert first["looks_so_far"] == again["looks_so_far"] == 1 and again["repeat_of"] is not None
    assert [(row.status, row.looks) for row in mem.rows] == [("ok", 1), ("rejected", 0), ("ok", 0)]


def test_fewer_than_two_months_is_rejected_not_t_zero(env):
    client, mem, train = env
    one = client.post("/tests", json=_spec(start=200005, end=200005))           # one monthly spread
    assert one.status_code == 422 and "fewer than 2 months" in one.json()["errors"][0] and "V1 (1)" in one.json()["errors"][0]
    assert "results" not in one.json() and mem.rows[-1].status == "rejected" and mem.rows[-1].looks == 0
    two = client.post("/tests", json=_spec(start=200005, end=200006)).json()    # two spreads: a t exists
    assert two["looks_so_far"] == 1 and two["results"][0]["n_months"] == 2
    w = train[(train["month"] >= 200005) & (train["month"] <= 200006)]
    expected = long_short(w["month"].to_numpy(), w["V1"].to_numpy(), w["ret_next"].to_numpy(), 10).t
    assert two["results"][0]["t_stat"] == pytest.approx(expected, rel=1e-9)


def test_multi_variable_request_rejected_whole_if_one_variable_has_too_few_months(env, monkeypatch):
    # A variable with no usable months (all missing in the window) rejects the whole request:
    # no partial results and nothing counted for the other variables.
    client, mem, _ = env
    import test_interface.cases as cases

    real = cases._load_frame

    def with_missing_v3(path):
        df = real(path).copy()
        df["V3"] = np.nan
        return df

    cases._load_frame.cache_clear()
    monkeypatch.setattr(cases, "_load_frame", with_missing_v3)
    r = client.post("/tests", json=_spec(variables=("V1", "V3")))
    assert r.status_code == 422 and "V3 (0)" in r.json()["errors"][0]
    assert mem.rows[-1].status == "rejected" and mem.rows[-1].looks == 0


def test_cap_per_run(env):
    client, _, _ = env
    assert client.post("/tests", json=_spec(variables=("V1", "V2", "V3"))).status_code == 200
    assert client.post("/tests", json=_spec(variables=("V1", "V2", "V3"), n_groups=5)).status_code == 200
    r = client.post("/tests", json=_spec(variables=("V1",), n_groups=4))
    assert r.status_code == 422 and "cap of 6" in r.json()["errors"][0]


def test_result_validates_against_schema(env):
    import jsonschema

    client, _, _ = env
    body = client.post("/tests", json=_spec(variables=("V1", "V2"))).json()
    jsonschema.validate(body, json.loads((REPO / "schemas" / "result.schema.json").read_text()))


def test_failed_log_write_returns_no_result(env, monkeypatch):
    client, mem, _ = env

    def boom(row):
        raise RuntimeError("db down")

    monkeypatch.setattr(mem, "insert", boom)
    r = client.post("/tests", json=_spec())
    assert r.status_code == 503 and "results" not in r.json()
