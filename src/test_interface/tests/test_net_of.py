"""net_of: a candidate tested net of other candidates of the same case (conditional.py).
In-memory log, a synthetic case with a known answer. No Docker, no database."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from generator.stats import long_short

from test_interface.app import create_app
from test_interface.conditional import net_of_score
from test_interface.config import Settings
from test_interface.log import MemoryLog

from .test_service import CLAIM_SCHEMA, REPO, _spec, env  # noqa: F401  (env is a fixture)

CASE = "c-0000000002"


def _net_case(root: Path, rho: float = 0.6, seed: int = 21) -> pd.DataFrame:
    """V1 carries the effect. V2 = rho * V1 + noise and has no effect of its own. V3 is noise."""
    rng = np.random.default_rng(seed)
    n_firms, n_months = 200, 48
    months = [200001 + 100 * (i // 12) + i % 12 for i in range(n_months)]
    month = np.repeat(months, n_firms)
    n = len(month)
    a = rng.standard_normal(n)
    b = rho * a + np.sqrt(1 - rho ** 2) * rng.standard_normal(n)
    c = rng.standard_normal(n)
    ret = 0.012 * a + 0.05 * rng.standard_normal(n)
    df = pd.DataFrame({"permno": np.tile(np.arange(10001, 10001 + n_firms), n_months), "month": month,
                       "V1": a, "V2": b, "V3": c, "ret_next": ret})
    d = root / CASE
    d.mkdir(parents=True)
    df.to_parquet(d / "train.parquet", index=False)
    meta = {"case_id": CASE, "dataset_fingerprint": "fp1:" + "c" * 64,
            "train_months": {"start": months[0], "end": months[-1], "n": n_months}, "columns": list(df.columns),
            "candidates": [{"variable": v, "definition": v} for v in ("V1", "V2", "V3")], "controls": [],
            "claim_schema": CLAIM_SCHEMA, "suite_version": "v1", "suite_build_id": "0123456789abcdef"}
    (d / "case.json").write_text(json.dumps(meta))
    return df


@pytest.fixture
def net_env(tmp_path):
    root = tmp_path / "cases"
    df = _net_case(root)
    s = Settings(case_roots=(root,), schemas_dir=REPO / "schemas", database_url=None, team_id="team-t")
    mem = MemoryLog()
    return TestClient(create_app(s, mem)), mem, df


def _net(variable, net_of=None, run="r-bbbb", **test):
    extra = {"net_of": list(net_of)} if net_of is not None else {}
    return _spec(case=CASE, run=run, variables=(variable,), **extra, **test)


def _t(client, spec) -> float:
    r = client.post("/tests", json=spec)
    assert r.status_code == 200, r.json()
    return r.json()["results"][0]["t_stat"]


def test_a_copy_of_a_real_predictor_disappears_net_of_it(net_env):
    client, _, _ = net_env
    alone_a, alone_b = _t(client, _net("V1")), _t(client, _net("V2"))
    b_net_a, a_net_b = _t(client, _net("V2", ["V1"])), _t(client, _net("V1", ["V2"]))
    assert alone_a > 5 and alone_b > 3              # the copy is significant on its own
    assert abs(b_net_a) < 2                         # and has nothing left once the real one is controlled for
    assert a_net_b > 4                              # the real one survives the control
    assert abs(_t(client, _net("V3", ["V1", "V2"]))) < 2.5      # two controls are accepted; noise stays noise


def test_net_of_matches_the_residual_computed_by_hand(net_env):
    from scipy.stats import norm

    client, _, df = net_env
    r = client.post("/tests", json=_net("V2", ["V1"])).json()
    month = df["month"].to_numpy()
    resid = np.empty(len(df))
    for mth in np.unique(month):
        i = np.flatnonzero(month == mth)
        y = norm.ppf((pd.Series(df["V2"].to_numpy()[i]).rank().to_numpy() - 0.5) / len(i))
        x = norm.ppf((pd.Series(df["V1"].to_numpy()[i]).rank().to_numpy() - 0.5) / len(i))
        slope = np.cov(x, y, bias=True)[0, 1] / np.var(x)
        resid[i] = y - y.mean() - slope * (x - x.mean())
    ls = long_short(month, resid, df["ret_next"].to_numpy(), 10)
    assert r["results"][0]["t_stat"] == pytest.approx(ls.t, rel=1e-6)
    assert r["net_of"] == ["V1"]


def test_net_of_is_its_own_test_and_its_own_look(net_env):
    client, mem, _ = net_env
    plain = client.post("/tests", json=_net("V2")).json()
    net = client.post("/tests", json=_net("V2", ["V1"])).json()
    assert plain["spec_hash"] != net["spec_hash"] and "net_of" not in plain
    assert net["looks_this_call"] == 1 and net["looks_so_far"] == 2 and net["repeat_of"] is None
    assert mem.rows[-1].spec["test"]["net_of"] == ["V1"] and mem.rows[-1].looks == 1      # logged with what it is net of
    # the same request again is a repeat and counts nothing; the order of the names does not matter
    again = client.post("/tests", json=_net("V2", ["V1"])).json()
    assert again["looks_this_call"] == 0 and again["looks_so_far"] == 2 and again["net_of"] == ["V1"]
    two = client.post("/tests", json=_net("V3", ["V2", "V1"])).json()
    swapped = client.post("/tests", json=_net("V3", ["V1", "V2"])).json()
    assert two["spec_hash"] == swapped["spec_hash"] and swapped["looks_this_call"] == 0 and two["net_of"] == ["V1", "V2"]
    assert two["looks_so_far"] == 3


def test_an_empty_net_of_is_the_plain_test(net_env):
    client, _, _ = net_env
    plain = client.post("/tests", json=_net("V1")).json()
    empty = client.post("/tests", json=_net("V1", [])).json()
    assert empty["spec_hash"] == plain["spec_hash"] and empty["looks_this_call"] == 0 and "net_of" not in empty


def test_net_of_refusals_are_logged_and_uncounted(net_env):
    client, mem, _ = net_env
    for bad, msg in [
        (_net("V1", ["V9"]), "net_of: not in the case's candidate list"),
        (_net("V1", ["V1"]), "net of itself"),
        (_net("V1", ["V2", "V3", "V4", "V5", "V6", "V7"]), "schema"),      # at most five
        (_net("V1", ["V2", "V2"]), "schema"),                # no duplicates
        (_net("V1", ["size"]), "schema"),                    # candidates only, by name
    ]:
        r = client.post("/tests", json=bad)
        assert r.status_code == 422 and msg in " ".join(r.json()["errors"]) and r.json()["counted"] is False, (bad, r.json())
    assert all(row.status == "rejected" and row.looks == 0 for row in mem.rows) and len(mem.rows) == 5
    assert client.post("/tests", json=_net("V1", ["V2"])).json()["looks_so_far"] == 1


def test_a_firm_with_a_missing_value_has_no_residual():
    month = np.repeat([1, 2], 6)
    v = np.array([1.0, 2, 3, 4, 5, 6, 1, 2, 3, 4, 5, np.nan])
    other = np.array([2.0, 1, 4, 3, np.nan, 5, 1, 2, 3, 4, 5, 6])
    out = net_of_score(month, v, [other])
    assert np.isnan(out[4]) and np.isnan(out[11]) and np.isfinite(np.delete(out, [4, 11])).all()
    assert abs(out[:4].sum() + out[5]) < 1e-9                      # residuals sum to zero within a month
    # a month with too few firms for the regression has no residual
    assert np.isnan(net_of_score(np.array([1, 1]), np.array([1.0, 2.0]), [np.array([2.0, 1.0])])).all()
    with pytest.raises(ValueError):
        net_of_score(month, v, [])


# ---- when the residual would not mean what it says ---------------------------------------------------

EDGE = "c-0000000003"


def _levels(x: np.ndarray, month: np.ndarray, k: int) -> np.ndarray:
    """x cut into k equal-sized levels within each month."""
    rank = pd.Series(x).groupby(month).rank(pct=True).to_numpy()
    return np.minimum(np.floor(rank * k), k - 1)


@pytest.fixture
def edge_env(tmp_path):
    """V1 carries the effect. The other candidates are things a control or a tested variable can be:
        V2  exp(V1): the same ranks as V1          V6  3 levels, correlated 0.6 with V1
        V3  noise                                  V7  50 levels, correlated 0.6 with V1
        V4  a constant                             V8  minus V1
        V5  noise, present for 30% of firms        V9  continuous, constant in the first month only
    """
    rng = np.random.default_rng(5)
    n_firms, n_months = 200, 48
    months = [200001 + 100 * (i // 12) + i % 12 for i in range(n_months)]
    month = np.repeat(months, n_firms)
    n = len(month)
    v1 = rng.standard_normal(n)
    latent = 0.6 * v1 + 0.8 * rng.standard_normal(n)
    v9 = rng.standard_normal(n)
    v9[month == months[0]] = 1.0
    cols = {"V1": v1, "V2": np.exp(v1), "V3": rng.standard_normal(n), "V4": np.ones(n),
            "V5": np.where(rng.random(n) < 0.7, np.nan, rng.standard_normal(n)),
            "V6": _levels(latent, month, 3), "V7": _levels(latent, month, 50), "V8": -v1, "V9": v9}
    ret = 0.012 * v1 + 0.05 * rng.standard_normal(n)
    df = pd.DataFrame({"permno": np.tile(np.arange(10001, 10001 + n_firms), n_months), "month": month, **cols, "ret_next": ret})
    root = tmp_path / "cases"
    d = root / EDGE
    d.mkdir(parents=True)
    df.to_parquet(d / "train.parquet", index=False)
    meta = {"case_id": EDGE, "dataset_fingerprint": "fp1:" + "e" * 64,
            "train_months": {"start": months[0], "end": months[-1], "n": n_months}, "columns": list(df.columns),
            "candidates": [{"variable": v, "definition": v} for v in cols], "controls": [],
            "claim_schema": CLAIM_SCHEMA, "suite_version": "v1", "suite_build_id": "0123456789abcdef"}
    (d / "case.json").write_text(json.dumps(meta))
    s = Settings(case_roots=(root,), schemas_dir=REPO / "schemas", database_url=None, team_id="team-t")
    mem = MemoryLog()
    return TestClient(create_app(s, mem)), mem, df


def _edge(variable, net_of=None, **test):
    extra = {"net_of": list(net_of)} if net_of is not None else {}
    return _spec(case=EDGE, run="r-cccc", variables=(variable,), **extra, **test)


def test_a_variable_with_few_distinct_values_is_refused_as_tested_variable_and_as_control(edge_env):
    client, mem, _ = edge_env
    # 3 levels net of the real predictor: the residual is the control's score inside each level, and
    # a sort on it would be significant for a variable with nothing of its own
    for bad in (_edge("V6", ["V1"]), _edge("V6", ["V1"], n_groups=3), _edge("V1", ["V6"]), _edge("V3", ["V1", "V6"])):
        r = client.post("/tests", json=bad)
        assert r.status_code == 422 and r.json()["counted"] is False, r.json()
        assert "distinct values" in " ".join(r.json()["errors"]) and "V6 (3)" in " ".join(r.json()["errors"])
    assert all(row.status == "rejected" and row.looks == 0 for row in mem.rows) and len(mem.rows) == 4
    # the plain sort on 3 levels with 10 groups has no statistic either: the extreme groups are empty
    assert client.post("/tests", json=_edge("V6")).status_code == 422
    # 50 levels is enough, and a variable that only copies V1 has nothing left net of it
    r = client.post("/tests", json=_edge("V7", ["V1"]))
    assert r.status_code == 200 and abs(r.json()["results"][0]["t_stat"]) < 2.5 and r.json()["looks_this_call"] == 1
    assert client.post("/tests", json=_edge("V7")).json()["results"][0]["t_stat"] > 3      # significant on its own


def test_a_control_with_no_variation_is_refused(edge_env):
    client, mem, _ = edge_env
    r = client.post("/tests", json=_edge("V1", ["V4"]))           # a constant: the "net" result would be the plain one
    assert r.status_code == 422 and "no variation" in " ".join(r.json()["errors"]) and r.json()["counted"] is False
    r = client.post("/tests", json=_edge("V1", ["V9"]))           # flat in one month only, 200 values in the others
    assert r.status_code == 422 and "no variation in at least one month" in " ".join(r.json()["errors"])
    assert "distinct values" not in " ".join(r.json()["errors"])
    assert [row.looks for row in mem.rows] == [0, 0]
    assert client.post("/tests", json=_edge("V1", ["V3"])).json()["looks_so_far"] == 1


def test_a_variable_fully_explained_by_its_controls_has_a_statistic_of_zero(edge_env):
    client, mem, _ = edge_env
    plain = client.post("/tests", json=_edge("V1")).json()["results"][0]
    assert plain["t_stat"] > 5 and "net_of_note" not in plain and "net_of_coverage" not in plain
    for control in ("V2", "V8"):                                  # the same ranks, and the mirror image
        r = client.post("/tests", json=_edge("V1", [control]))
        row = r.json()["results"][0]
        assert r.status_code == 200 and row["t_stat"] == 0.0 and row["signed_t"] == 0.0 and row["passes_hurdle"] is False
        assert row["net_of_note"] == "fully explained by the net_of variables" and row["n_months"] == 48
        assert r.json()["looks_this_call"] == 1                   # a counted look with a truthful answer
    assert sum(row.looks for row in mem.rows) == 3


def test_net_of_reports_how_much_of_the_sample_is_left(edge_env):
    client, _, df = edge_env
    full = client.post("/tests", json=_edge("V1", ["V3"])).json()["results"][0]
    sparse = client.post("/tests", json=_edge("V1", ["V5"])).json()["results"][0]
    assert full["net_of_coverage"] == 1.0
    assert sparse["net_of_coverage"] == pytest.approx(df["V5"].notna().mean(), abs=1e-4) == pytest.approx(0.3, abs=0.03)
    assert sparse["t_stat"] > 2 and "net_of_note" not in sparse      # an answer on a smaller sample; reported, never refused


def test_up_to_five_controls_are_accepted(edge_env):
    client, _, _ = edge_env
    r = client.post("/tests", json=_edge("V1", ["V3", "V7"]))
    assert r.status_code == 200 and r.json()["net_of"] == ["V3", "V7"]
    six = client.post("/tests", json=_edge("V1", ["V2", "V3", "V5", "V7", "V8", "V9"]))
    assert six.status_code == 422 and "schema" in " ".join(six.json()["errors"])
    # five names pass the schema; this set is refused for what the data shows, a flat control
    five = client.post("/tests", json=_edge("V1", ["V3", "V5", "V7", "V4", "V9"]))
    assert five.status_code == 422 and "schema" not in " ".join(five.json()["errors"])


def test_the_diagnostics_of_one_residual():
    from test_interface.conditional import net_of

    rng = np.random.default_rng(1)
    month = np.repeat([1, 2, 3], 50)
    v, other = rng.standard_normal(150), rng.standard_normal(150)
    flat = other.copy()
    flat[month == 2] = 7.0
    a = net_of(month, v, [other])
    assert a.used_months == 3 and a.coverage == 1.0 and a.median_distinct == (50, 50) and a.constant_controls == ()
    assert a.median_r2 is not None and 0 <= a.median_r2 < 0.3
    assert net_of(month, v, [other, flat]).constant_controls == (1,)
    assert net_of(month, v, [np.exp(v)]).median_r2 == pytest.approx(1.0, abs=1e-12)
    half = np.where(np.arange(150) % 2 == 0, np.nan, other)
    assert net_of(month, v, [half]).coverage == pytest.approx(0.5)
    empty = net_of(month, v, [np.full(150, np.nan)])
    assert empty.used_months == 0 and empty.median_r2 is None and np.isnan(empty.score).all() and empty.coverage == 0.0


def test_requests_made_before_net_of_keep_their_hash(env):  # noqa: F811
    # the canonical spec of a plain test has no net_of key, so rows already in the log still match
    client, mem, _ = env
    client.post("/tests", json=_spec())
    assert "net_of" not in mem.rows[-1].spec["test"]
