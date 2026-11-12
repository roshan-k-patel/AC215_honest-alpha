"""Twin tier: two real signals that are correlated with each other, both planted."""

import importlib.util
import json
import sys

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from generator.base import load_base
from generator.build import build_suite
from generator.config import SuiteSpec, load_spec
from generator.io import write_json, write_parquet
from generator.plant import planted_component, planting_score
from generator.sanity import run_sanity
from generator.stats import long_short, net_of_residual
from generator.synthetic import make_signal_doc, make_synthetic_panel
from conftest import REPO, SPEC_PATH, TEST_SEED

V2 = REPO / "specs" / "suite_v2.yaml"
TAU = 2.9


def _twin_tier(**kw):
    return {"id": 5, "n_cases": 3, "n_candidates": 6, "max_abs_rho": 0.5,
            "twin": {"min_abs_rho": 0.5, "max_abs_rho": 0.8},
            "planted": [{"tau_holdout": TAU, "sign": "published"}, {"tau_holdout": TAU, "sign": "reinforce"}]} | kw


def _conditional():
    """The test interface's net-of module, loaded from its file: the generator's environment does
    not install the test interface, and the module itself needs only numpy, scipy and the generator."""
    path = REPO / "src" / "test_interface" / "test_interface" / "conditional.py"
    spec = importlib.util.spec_from_file_location("ti_conditional", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ti_conditional"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_twin_config_validation():
    raw = load_spec(V2).model_dump(mode="json")
    ok = SuiteSpec.model_validate(raw | {"tiers": [_twin_tier()]})
    assert ok.tiers[0].twin is not None and [p.sign for p in ok.tiers[0].planted] == ["published", "reinforce"]
    one = [{"tau_holdout": TAU, "sign": "published"}]
    bad = {
        "one planted signal": _twin_tier(planted=one),
        "three planted signals": _twin_tier(planted=one + [{"tau_holdout": TAU, "sign": "reinforce"}] * 2),
        "second sign is not reinforce": _twin_tier(planted=one * 2),
        "first sign is reinforce": _twin_tier(planted=[{"tau_holdout": TAU, "sign": "reinforce"}] * 2),
        "band overlaps ordinary candidates": _twin_tier(twin={"min_abs_rho": 0.4, "max_abs_rho": 0.8}),
        "band upside down": _twin_tier(twin={"min_abs_rho": 0.8, "max_abs_rho": 0.5}),
        "unknown key": _twin_tier(twin={"min_abs_rho": 0.5, "max_abs_rho": 0.8, "typo": 1}),
        "twin and relative together": _twin_tier(relative={"min_abs_rho": 0.5, "max_abs_rho": 0.8}),
        # reinforce has a meaning only next to a twin
        "reinforce outside a twin tier": {"id": 1, "n_cases": 1, "n_candidates": 6, "max_abs_rho": 0.5,
                                          "planted": [{"tau_holdout": TAU, "sign": "reinforce"}]},
    }
    for why, tier in bad.items():
        with pytest.raises(ValidationError):
            SuiteSpec.model_validate(raw | {"tiers": [tier]})
            pytest.fail(f"accepted: {why}")


def test_specs_without_a_twin_keep_their_hash_and_the_twin_spec_is_as_agreed():
    # the manifests of the built suites record these; a changed hash would orphan a built suite
    hashes = {
        "v1": "7c989505998658e2d3c526924b5d68e523f58672a55186af7c832e0ba8ad9f12",
        "v2": "4730a686455817e1f25a77b3bbd04c120b25501dd88e1c259ae576891bed7fe3",
        "v3_dev": "cb9e6a49f301c8001ec56ac267f1c9d09539ae8d8b7a1af256c83eadcd649b67",
        "v3_holdout": "fef4ebec7d06252fc5c838256a667fcfeff7dfe81096db93335417c2faba7759",
        "v3_null": "3e7b6131294942885b315dcc87939e147df17af8e887adcf36a866cdf18afd7b",
        "v3_signal": "bbda96ffc2a168e12bea1f81ceb146565968705b35b61283217a4ceed0348ce4",
    }
    specs = {v: load_spec(REPO / "specs" / f"suite_{v}.yaml") for v in hashes}
    assert {v: s.spec_hash() for v, s in specs.items()} == hashes
    twin, hold = load_spec(REPO / "specs" / "suite_v3_twin.yaml"), specs["v3_holdout"]
    shared = {"suite_version", "seed_namespace", "tiers"}
    assert twin.model_dump(exclude=shared) == hold.model_dump(exclude=shared)        # v3_holdout's settings
    assert twin.suite_version == "v3_twin" and twin.seed_namespace == "v3-twin"
    assert twin.seed_namespace not in {s.seed_namespace for s in specs.values()}       # shares no draw with another suite
    assert {t.id: t.n_cases for t in twin.tiers} == {5: 10, 6: 10}
    for t, tau in zip(twin.tiers, (2.9, 2.3)):
        assert t.n_candidates == 10 and t.max_abs_rho == 0.5 and t.relative is None
        assert (t.twin.min_abs_rho, t.twin.max_abs_rho) == (0.5, 0.8)
        assert [(p.calibrated_on, p.target_tau, p.sign) for p in t.planted] == \
            [("holdout", tau, "published"), ("holdout", tau, "reinforce")]


def test_net_of_residual_is_the_test_interface_statistic(panel):
    cond = _conditional()
    month = panel["month"].to_numpy()
    v, a, b = (panel[c].to_numpy() for c in ("S01", "S02", "S03"))       # each has missing values
    for others in ([a], [a, b]):
        mine, theirs = net_of_residual(month, v, others), cond.net_of(month, v, others).score
        assert np.isnan(mine).sum() > 0 and np.isfinite(mine).sum() > 0
        np.testing.assert_array_equal(mine, theirs)                       # the same numbers, NaN in the same rows
    with pytest.raises(ValueError):
        net_of_residual(month, v, [])


def _base(tmp_path_factory, copy_sign: int):
    """Synthetic base where S13 is a noisy copy of S05 or of its negative: the only in-band pair."""
    d = tmp_path_factory.mktemp("base")
    rng = np.random.default_rng(11)
    panel = make_synthetic_panel(rng, n_firms=200, n_months=120)
    panel["S13"] = copy_sign * panel["S05"] + rng.normal(0, 1.17, len(panel))
    write_parquet(panel, d / "panel.parquet")
    (d / "signal_doc.csv").write_text(make_signal_doc(panel, rng).to_csv(index=False))
    write_json({"returns_source": "simulated"}, d / "base_meta.json")
    return d


def _spec():
    raw = load_spec(SPEC_PATH).model_dump(mode="json")
    raw["suite_version"], raw["seed_namespace"] = "pair_test", "pair-test"
    raw["oracle"]["n_sims"], raw["sanity"]["tier0_null_sims"] = 50, 50
    raw["tiers"] = [{**raw["tiers"][0], "n_cases": 1, "n_candidates": 6}, _twin_tier()]
    return SuiteSpec.model_validate(raw)


def _build(base_dir, out):
    spec = _spec()
    template = (REPO / spec.brief.template).read_text()
    schema = json.loads((REPO / "schemas" / "claim.schema.json").read_text())
    return build_suite(spec, load_base(base_dir), TEST_SEED, template, schema, out, "abc123")


@pytest.fixture(scope="module", params=[1, -1], ids=["positive pair", "negative pair"])
def twin_suite(request, tmp_path_factory):
    base = _base(tmp_path_factory, request.param)
    out = tmp_path_factory.mktemp("suite") / "pair_test"
    return out, _build(base, out), base, request.param


def _twin_cases(out, manifest):
    for c in manifest["cases"]:
        if c["tier"] == 5:
            oid = c["opaque_id"]
            key = json.loads((out / "answer_keys" / oid / "answer_key.json").read_text())
            train = pd.read_parquet(out / "cases" / oid / "train.parquet")
            planted = pd.read_parquet(out / "answer_keys" / oid / "planted.parquet")
            yield key, train, train.merge(planted, on=["permno", "month"], how="left")["planted"].to_numpy()


def test_both_signals_are_planted_and_their_signs_reinforce(twin_suite):
    out, manifest, _, copy_sign = twin_suite
    n = 0
    for key, train, planted in _twin_cases(out, manifest):
        n += 1
        a, b = key["planted"]
        assert {a["signal"], b["signal"]} == {"S05", "S13"} and a["variable"] != b["variable"]
        assert "relatives" not in key                                    # both are real: no padding relative
        tw = key["twin"]
        assert tw["abs_rank_corr_band"] == [0.5, 0.8] and 0.5 <= abs(tw["rank_corr"]) <= 0.8
        assert np.sign(tw["rank_corr"]) == copy_sign
        # the first takes its published sign, the second the sign that makes the two add
        assert a["sign_rule"] == "published" and a["d"] == a["published_sign"]
        assert b["sign_rule"] == "reinforce" and b["d"] == a["d"] * copy_sign
        # the planted component is exactly the sum of the two effects, each with its own beta and sign
        month = train["month"].to_numpy()
        parts = {p["variable"]: planted_component(planting_score(month, train[p["variable"]].to_numpy()), p["beta"], p["d"])
                 for p in (a, b)}
        np.testing.assert_allclose(planted, parts[a["variable"]] + parts[b["variable"]], atol=1e-12)
        assert a["beta"] > 0 and b["beta"] > 0
    assert n == 3
    tier0 = next(c for c in manifest["cases"] if c["tier"] == 0)
    assert "twin" not in json.loads((out / "answer_keys" / tier0["opaque_id"] / "answer_key.json").read_text())


def test_each_effect_is_calibrated_alone_and_the_key_separates_the_parts(twin_suite):
    out, manifest, _, _ = twin_suite
    cond = _conditional()
    gain = []
    for key, train, planted in _twin_cases(out, manifest):
        month, ret = train["month"].to_numpy(), train["ret_next"].to_numpy()
        a, b = key["planted"]
        for me, other in ((a, b), (b, a)):
            v, o = train[me["variable"]].to_numpy(), train[other["variable"]].to_numpy()
            # calibrated as if the other effect were absent: its own expected holdout t is the target
            assert me["calibrated_on"] == "holdout" and me["target_tau"] == TAU
            assert me["expected_holdout_tau"] == pytest.approx(TAU, abs=1e-9)
            # the other effect adds to it in both splits, because the signs reinforce
            assert me["expected_holdout_tau_with_twin"] > me["expected_holdout_tau"] + 0.5
            assert me["expected_train_tau_with_twin"] > me["expected_train_tau"] + 0.5
            # realized t is the candidate's own test, signed; it includes the spill-over
            assert me["realized_train_t"] == pytest.approx(me["d"] * key["candidate_t"][me["variable"]]["train_t"])
            assert me["realized_train_t"] == pytest.approx(me["d"] * long_short(month, v, ret).t)
            # own-effect t: the same test on returns with the other signal's component taken out
            theirs = planted_component(planting_score(month, o), other["beta"], other["d"])
            assert me["own_effect_train_t"] == pytest.approx(me["d"] * long_short(month, v, ret - theirs).t, abs=1e-8)
            gain.append(me["realized_train_t"] - me["own_effect_train_t"])
            # net of the twin: the statistic the test interface returns for net_of=[the other]
            net = me["d"] * long_short(month, cond.net_of(month, v, [o]).score, ret).t
            assert me["net_of_twin_train_t"] == pytest.approx(net, abs=1e-9)
            assert key["twin"]["net_of_other_train_t"][me["variable"]] == me["net_of_twin_train_t"]
            assert me["net_of_twin_train_t"] < me["realized_train_t"]    # the control takes the shared part away
            assert 0.0 <= me["oracle_power"] <= me["oracle_power_train"] <= 1.0
    assert len(gain) == 6 and min(gain) > 0                              # the other effect raised every marginal t


def test_twin_build_is_deterministic(twin_suite, tmp_path):
    out, manifest, base, _ = twin_suite
    again = _build(base, tmp_path / "pair_test")
    assert again["suite_build_id"] == manifest["suite_build_id"]
    assert again["files"] == manifest["files"] and again["cases"] == manifest["cases"]


def test_twin_case_files_do_not_leak_and_sanity_passes(twin_suite):
    out, manifest, _, _ = twin_suite
    for c in manifest["cases"]:
        text = "".join((out / "cases" / c["opaque_id"] / f).read_text() for f in ("brief.md", "case.json"))
        assert "twin" not in text.lower() and "reinforce" not in text.lower() and "S13" not in text and "S05" not in text
    checks = run_sanity(out)
    assert all(checks.values()), checks
    assert checks["twin pairs within their rank-correlation band"]
    assert checks["twin signals with a realized training t above the hurdle (at least three in four)"]
    report = (out / "sanity" / "report.md").read_text()
    assert "## Twin tiers: two real signals that are correlated" in report and "## Tier 5: planted" in report
    assert "This is a twin tier" in report
