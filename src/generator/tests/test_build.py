"""End-to-end build on a small synthetic base: determinism, directory separation,
answer-key consistency."""

import json

import numpy as np
import pandas as pd
import pytest

from generator.base import load_base
from generator.build import CASE_FILES, MANIFEST, OUTPUT_DIRS, build_suite
from generator.config import SuiteSpec, load_spec
from generator.io import hash_tree, write_json, write_parquet
from generator.sanity import run_sanity
from generator.synthetic import make_signal_doc, make_synthetic_panel
from conftest import REPO, SPEC_PATH, TEST_SEED


@pytest.fixture(scope="module")
def base_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("base")
    rng = np.random.default_rng(11)
    panel = make_synthetic_panel(rng, n_firms=200, n_months=120)
    write_parquet(panel, d / "panel.parquet")
    (d / "signal_doc.csv").write_text(make_signal_doc(panel, rng).to_csv(index=False))
    write_json({"returns_source": "simulated"}, d / "base_meta.json")
    return d


def _build(base_dir, out, git_commit="abc123"):
    spec = load_spec(SPEC_PATH)
    template = (REPO / spec.brief.template).read_text()
    schema = json.loads((REPO / "schemas" / "claim.schema.json").read_text())
    return build_suite(spec, load_base(base_dir), TEST_SEED, template, schema, out, git_commit)


@pytest.fixture(scope="module")
def suite(base_dir, tmp_path_factory):
    out = tmp_path_factory.mktemp("suite") / "v1"
    manifest = _build(base_dir, out)
    return out, manifest


def _manifest_without_commit(path):
    m = json.loads(path.read_text())
    m.pop("git_commit")
    return m


def test_determinism_two_builds_identical(suite, base_dir, tmp_path):
    out1, _ = suite
    out2 = tmp_path / "v1"
    _build(base_dir, out2, git_commit="different-commit")
    assert hash_tree(out1, OUTPUT_DIRS) == hash_tree(out2, OUTPUT_DIRS)
    assert _manifest_without_commit(out1 / MANIFEST) == _manifest_without_commit(out2 / MANIFEST)


def test_refuses_to_overwrite(suite, base_dir):
    out, _ = suite
    with pytest.raises(FileExistsError):
        _build(base_dir, out)


def test_directory_separation_and_leak_checks(suite):
    out, manifest = suite
    for c in manifest["cases"]:
        assert {p.name for p in (out / "cases" / c["opaque_id"]).iterdir()} == CASE_FILES
        assert {p.name for p in (out / "holdout" / c["opaque_id"]).iterdir()} == {"holdout.parquet"}
        assert {p.name for p in (out / "answer_keys" / c["opaque_id"]).iterdir()} == {"answer_key.json", "planted.parquet", "sims.parquet"}
        case = json.loads((out / "cases" / c["opaque_id"] / "case.json").read_text())
        assert case["case_id"] == c["opaque_id"]
        assert not {"tier", "seed", "case_seed", "planted"} & set(case)
    checks = run_sanity(out)
    assert all(checks.values()), checks


def test_answer_keys_consistent(suite):
    out, manifest = suite
    for c in manifest["cases"]:
        oid = c["opaque_id"]
        key = json.loads((out / "answer_keys" / oid / "answer_key.json").read_text())
        planted = pd.read_parquet(out / "answer_keys" / oid / "planted.parquet")
        assert key["tier"] == c["tier"] and len(key["candidates"]) == 10
        if c["tier"] == 0:
            assert key["planted"] == [] and (planted["planted"] == 0).all()
            continue
        (p,) = key["planted"]
        assert p["d_matches_published"] and p["sign_rule"] == "published"
        assert p["signal"] == key["candidates"][p["variable"]]
        assert 1.0 < p["realized_train_t"] < 7.0  # tau = 4, +-3 sd
        # train returns = shuffled noise + planted; planted component lines up by row
        train = pd.read_parquet(out / "cases" / oid / "train.parquet")
        merged = train.merge(planted, on=["permno", "month"], how="left")
        assert merged["planted"].notna().all()
        assert merged[p["variable"]].corr(merged["planted"], method="spearman") * p["d"] > 0.9


def test_case_months(suite):
    out, manifest = suite
    oid = manifest["cases"][0]["opaque_id"]
    train = pd.read_parquet(out / "cases" / oid / "train.parquet")
    hold = pd.read_parquet(out / "holdout" / oid / "holdout.parquet")
    n_train, n_hold = manifest["split"]["train"][2], manifest["split"]["holdout"][2]
    assert (train["month"].nunique(), hold["month"].nunique()) == (n_train, n_hold) == (83, 36)
    controls = list(load_spec(SPEC_PATH).controls.as_dict())
    assert list(train.columns) == ["permno", "month"] + [f"V{i}" for i in range(1, 11)] + controls + ["ret_next"]


def test_verify_passes_then_detects_tampering(suite, base_dir, tmp_path):
    import shutil

    from generator.build import verify_suite

    src, _ = suite
    out = tmp_path / "v1"
    shutil.copytree(src, out)
    spec = load_spec(SPEC_PATH)
    template = (REPO / spec.brief.template).read_text()
    schema = json.loads((REPO / "schemas" / "claim.schema.json").read_text())
    assert all(verify_suite(spec, load_base(base_dir), TEST_SEED, template, schema, out).values())
    brief = next((out / "cases").iterdir()) / "brief.md"
    brief.write_text(brief.read_text() + "edited\n")
    checks = verify_suite(spec, load_base(base_dir), TEST_SEED, template, schema, out, case_ids=[])
    assert not checks["stored files match manifest hashes"]


def test_v2_style_build_namespaced_with_one_sanity_section_per_planted_tier(suite, base_dir, tmp_path):
    """A second planted tier and a seed namespace, as in suite_v2.yaml (small: 1-2 cases per tier)."""
    v1_out, v1_manifest = suite
    raw = load_spec(SPEC_PATH).model_dump(mode="json")
    raw["suite_version"], raw["seed_namespace"] = "v2", "v2"
    raw["oracle"]["n_sims"], raw["sanity"]["tier0_null_sims"] = 50, 50
    t1 = raw["tiers"][1]
    raw["tiers"] = [{**raw["tiers"][0], "n_cases": 1}, {**t1, "n_cases": 2},
                    {**t1, "id": 2, "n_cases": 2, "planted": [{**t1["planted"][0], "tau_holdout": 2.3}]}]
    spec = SuiteSpec.model_validate(raw)
    template = (REPO / spec.brief.template).read_text()
    schema = json.loads((REPO / "schemas" / "claim.schema.json").read_text())
    out = tmp_path / "v2"
    manifest = build_suite(spec, load_base(base_dir), TEST_SEED, template, schema, out, "abc123")

    # same team seed and case IDs as v1, different draws
    v1_ids = {c["case_id"]: c["opaque_id"] for c in v1_manifest["cases"]}
    assert all(c["opaque_id"] != v1_ids.get(c["case_id"]) for c in manifest["cases"])
    keys = {c["case_id"]: json.loads((out / "answer_keys" / c["opaque_id"] / "answer_key.json").read_text())
            for c in manifest["cases"]}
    assert keys["2-01"]["planted"][0]["target_tau"] == 2.3

    assert all(run_sanity(out).values())
    report = (out / "sanity" / "report.md").read_text()
    assert "## Planted tiers at a glance" in report
    assert "## Tier 1: planted" in report and "## Tier 2: planted" in report
    assert (out / "sanity" / "tier1_t_hist.png").exists() and (out / "sanity" / "tier2_t_hist.png").exists()
