"""Padding tier (suite v3): one planted signal plus one candidate deliberately correlated with it."""

import json

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from generator.base import load_base
from generator.build import build_suite
from generator.config import SuiteSpec, load_spec
from generator.draw import draw_with_relative
from generator.io import write_json, write_parquet
from generator.sanity import run_sanity
from generator.synthetic import make_signal_doc, make_synthetic_panel
from conftest import REPO, SPEC_PATH, TEST_SEED

V2 = REPO / "specs" / "suite_v2.yaml"


def _rho(names, pairs, default=0.1):
    r = pd.DataFrame(default, index=names, columns=names)
    for (a, b), v in pairs.items():
        r.loc[a, b] = r.loc[b, a] = v
    for n in names:
        r.loc[n, n] = 1.0
    return r


def test_draw_with_relative_band_and_others():
    names = [f"S{i}" for i in range(12)]
    rho = _rho(names, {("S1", "S2"): 0.65, ("S3", "S4"): -0.72, ("S5", "S6"): 0.9, ("S7", "S8"): 0.45})
    for seed in range(40):
        signals, rel = draw_with_relative(names, rho, 6, 0.5, 0.5, 0.8, np.random.default_rng(seed))
        planted = signals[0]
        assert signals[1] == rel and len(set(signals)) == 6
        assert 0.5 <= abs(rho.loc[planted, rel]) <= 0.8          # in the band, either sign
        assert {planted, rel} in ({"S1", "S2"}, {"S3", "S4"})      # 0.9 and 0.45 pairs are out of band
        others = signals[2:]
        assert all(abs(rho.loc[o, s]) < 0.5 for o in others for s in signals if s != o)
    # deterministic for a given generator state
    a = draw_with_relative(names, rho, 6, 0.5, 0.5, 0.8, np.random.default_rng(3))
    assert a == draw_with_relative(names, rho, 6, 0.5, 0.5, 0.8, np.random.default_rng(3))


def test_draw_with_relative_fails_loudly():
    names = [f"S{i}" for i in range(8)]
    with pytest.raises(ValueError, match="relative"):
        draw_with_relative(names, _rho(names, {}), 4, 0.5, 0.5, 0.8, np.random.default_rng(0))
    # a relative exists but the rest cannot be filled under max_abs_rho
    with pytest.raises(ValueError, match="cannot supply"):
        draw_with_relative(names, _rho(names, {("S1", "S2"): 0.6}, default=0.7), 4, 0.5, 0.5, 0.8,
                           np.random.default_rng(0))


def _padding_tier(**kw):
    return {"id": 4, "n_cases": 2, "n_candidates": 6, "max_abs_rho": 0.5,
            "relative": {"min_abs_rho": 0.5, "max_abs_rho": 0.8},
            "planted": [{"tau_holdout": 2.9, "sign": "published"}]} | kw


def test_relative_config_validation():
    raw = load_spec(V2).model_dump(mode="json")
    SuiteSpec.model_validate(raw | {"tiers": [_padding_tier()]})
    for bad in (_padding_tier(planted=[]),
                _padding_tier(relative={"min_abs_rho": 0.8, "max_abs_rho": 0.5}),
                _padding_tier(relative={"min_abs_rho": 0.4, "max_abs_rho": 0.8}),   # overlaps ordinary candidates
                _padding_tier(relative={"min_abs_rho": 0.5, "max_abs_rho": 0.8, "typo": 1})):
        with pytest.raises(ValidationError):
            SuiteSpec.model_validate(raw | {"tiers": [bad]})


def test_released_spec_hashes_unchanged_and_v3_suites_disjoint():
    # the manifests of the released builds record these (data/suite/v1, v2)
    assert load_spec(SPEC_PATH).spec_hash() == "7c989505998658e2d3c526924b5d68e523f58672a55186af7c832e0ba8ad9f12"
    assert load_spec(V2).spec_hash() == "4730a686455817e1f25a77b3bbd04c120b25501dd88e1c259ae576891bed7fe3"
    dev, hold = load_spec(REPO / "specs" / "suite_v3_dev.yaml"), load_spec(REPO / "specs" / "suite_v3_holdout.yaml")
    assert len({None, "v2", dev.seed_namespace, hold.seed_namespace}) == 4
    assert {t.id: t.n_cases for t in dev.tiers} == {0: 20, 1: 10, 2: 10, 3: 10, 4: 10}
    assert {t.id: t.n_cases for t in hold.tiers} == {0: 40, 1: 20, 2: 20, 3: 20, 4: 20}
    v2 = load_spec(V2)
    for s in (dev, hold):
        assert [t.planted for t in s.tiers[:4]] == [t.planted for t in v2.tiers]   # v2's holdout calibration
        assert s.tiers[4].relative is not None and s.tiers[4].planted == v2.tiers[1].planted
        assert s.model_dump(exclude={"suite_version", "seed_namespace", "tiers"}) == \
            v2.model_dump(exclude={"suite_version", "seed_namespace", "tiers"})


@pytest.fixture(scope="module")
def padding_suite(tmp_path_factory):
    """Synthetic base where S13 is a noisy copy of S05 (rank corr ~0.65): the only in-band pair."""
    d = tmp_path_factory.mktemp("base")
    rng = np.random.default_rng(11)
    panel = make_synthetic_panel(rng, n_firms=200, n_months=120)
    panel["S13"] = panel["S05"] + rng.normal(0, 1.17, len(panel))
    write_parquet(panel, d / "panel.parquet")
    (d / "signal_doc.csv").write_text(make_signal_doc(panel, rng).to_csv(index=False))
    write_json({"returns_source": "simulated"}, d / "base_meta.json")

    raw = load_spec(SPEC_PATH).model_dump(mode="json")
    raw["suite_version"], raw["seed_namespace"] = "v3_test", "v3-test"
    raw["oracle"]["n_sims"], raw["sanity"]["tier0_null_sims"] = 50, 50
    raw["tiers"] = [{**raw["tiers"][0], "n_cases": 1, "n_candidates": 6}, _padding_tier(n_cases=3)]
    spec = SuiteSpec.model_validate(raw)
    template = (REPO / spec.brief.template).read_text()
    schema = json.loads((REPO / "schemas" / "claim.schema.json").read_text())
    out = tmp_path_factory.mktemp("suite") / "v3_test"
    manifest = build_suite(spec, load_base(d), TEST_SEED, template, schema, out, "abc123")
    return out, manifest


def test_padding_answer_key_records_relative(padding_suite):
    out, manifest = padding_suite
    pad = [c for c in manifest["cases"] if c["tier"] == 4]
    assert len(pad) == 3
    for c in pad:
        key = json.loads((out / "answer_keys" / c["opaque_id"] / "answer_key.json").read_text())
        (p,) = key["planted"]
        (r,) = key["relatives"]
        assert r["relative_of"] == p["variable"] and r["variable"] != p["variable"]
        assert {p["signal"], r["signal"]} == {"S05", "S13"}
        assert key["candidates"][r["variable"]] == r["signal"]
        assert 0.5 <= abs(r["rank_corr"]) <= 0.8 and r["abs_rank_corr_band"] == [0.5, 0.8]
        # nothing is planted on the relative, but its sort captures part of the planted effect
        assert abs(r["true_effect_train_t"]) > 1.0
        assert np.sign(r["true_effect_train_t"]) == np.sign(r["rank_corr"]) * p["d"]
        assert r["realized_train_t"] == key["candidate_t"][r["variable"]]["train_t"]
    tier0 = next(c for c in manifest["cases"] if c["tier"] == 0)
    assert "relatives" not in json.loads((out / "answer_keys" / tier0["opaque_id"] / "answer_key.json").read_text())


def test_padding_case_files_do_not_leak_and_sanity_passes(padding_suite):
    out, manifest = padding_suite
    for c in manifest["cases"]:
        text = "".join((out / "cases" / c["opaque_id"] / f).read_text() for f in ("brief.md", "case.json"))
        assert "relative" not in text.lower() and "S13" not in text and "S05" not in text
    checks = run_sanity(out)
    assert all(checks.values()), checks
    assert checks["padding relatives within their rank-correlation band"]
    report = (out / "sanity" / "report.md").read_text()
    assert "## Padding tier: correlated relatives" in report and "## Tier 4: planted" in report
