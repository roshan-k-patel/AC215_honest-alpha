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
        (_net("V1", ["V2", "V3", "V1"]), "schema"),          # at most two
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


def test_requests_made_before_net_of_keep_their_hash(env):  # noqa: F811
    # the canonical spec of a plain test has no net_of key, so rows already in the log still match
    client, mem, _ = env
    client.post("/tests", json=_spec())
    assert "net_of" not in mem.rows[-1].spec["test"]
