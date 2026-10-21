"""Every schema in schemas/ is a valid 2020-12 schema, and what the generator writes validates
against case.schema.json. A case.json carrying answer-key material is rejected."""

import json

import jsonschema
import numpy as np
import pytest
from jsonschema import Draft202012Validator

from generator.base import load_base
from generator.build import build_suite
from generator.config import load_prepare_spec, load_spec
from generator.io import write_json, write_parquet
from generator.prepare import prepare
from generator.synthetic import make_signal_doc, make_synthetic_panel
from conftest import REPO, SPEC_PATH, TEST_SEED

SCHEMAS = REPO / "schemas"


def _schema(name):
    return json.loads((SCHEMAS / name).read_text())


@pytest.mark.parametrize("name", sorted(p.name for p in SCHEMAS.glob("*.schema.json")))
def test_schema_files_are_valid(name):
    Draft202012Validator.check_schema(_schema(name))


@pytest.fixture(scope="module")
def eval_case(tmp_path_factory):
    base = tmp_path_factory.mktemp("base")
    rng = np.random.default_rng(11)
    panel = make_synthetic_panel(rng, n_firms=200, n_months=120)
    write_parquet(panel, base / "panel.parquet")
    (base / "signal_doc.csv").write_text(make_signal_doc(panel, rng).to_csv(index=False))
    write_json({"returns_source": "simulated"}, base / "base_meta.json")
    spec = load_spec(SPEC_PATH)
    out = tmp_path_factory.mktemp("suite") / "v1"
    manifest = build_suite(spec, load_base(base), TEST_SEED, (REPO / spec.brief.template).read_text(),
                           _schema("claim.schema.json"), out, "abc123")
    oid = manifest["cases"][0]["opaque_id"]
    return json.loads((out / "cases" / oid / "case.json").read_text())


@pytest.fixture(scope="module")
def user_case(tmp_path_factory):
    d = tmp_path_factory.mktemp("upload")
    p = make_synthetic_panel(np.random.default_rng(1), n_firms=80, n_months=48, n_signals=3, start=201001)
    p[["permno", "month", "S01", "S02", "S03", "Size", "ret_next"]].to_csv(d / "upload.csv", index=False)
    (d / "dict.csv").write_text("variable,definition,role\nS01,First idea.,\nSize,Log size.,control\n")
    (d / "hyp.yaml").write_text("- {variable: S02, direction: negative, rationale: A story.}\n")
    spec = load_prepare_spec(REPO / "specs" / "prepare_v1.yaml")
    m = prepare(d / "upload.csv", d / "out", spec, (REPO / spec.brief_template).read_text(),
                _schema("claim.schema.json"), d / "dict.csv", d / "hyp.yaml")
    return json.loads((d / "out" / "cases" / m["dataset_id"] / "case.json").read_text())


def test_eval_case_json_matches_schema(eval_case):
    jsonschema.validate(eval_case, _schema("case.schema.json"))


def test_user_case_json_matches_schema(user_case):
    jsonschema.validate(user_case, _schema("case.schema.json"))
    assert user_case["return_panel_id"].startswith("rp1:")


def test_case_schema_rejects_answer_key_material(eval_case):
    for leak in ("tier", "seed", "case_seed", "planted"):
        bad = dict(eval_case, **{leak: 1})
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(bad, _schema("case.schema.json"))


def test_upload_manifest_sample_matches_schema():
    sample = {"dataset_hash": "0" * 64, "file": "data.csv"}      # what make prepare-demo writes
    jsonschema.validate(sample, _schema("upload_manifest.schema.json"))
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"file": "data.csv"}, _schema("upload_manifest.schema.json"))


def test_claim_spec_result_outcome_samples():
    jsonschema.validate({"case_id": "c-3b3e75d2db", "claims": []}, _schema("claim.schema.json"))
    jsonschema.validate({"case_id": "c-3b3e75d2db", "claims": [
        {"variable": "V2", "direction": "positive", "test": {"kind": "decile_long_short", "controls": []}, "t_stat": 2.4}]},
        _schema("claim.schema.json"))
    jsonschema.validate({"run_id": "r-1a", "case_id": "c-3b3e75d2db", "variables": ["V2", "V3"], "direction": "positive",
                         "test": {"kind": "decile_long_short", "n_groups": 10, "weighting": "equal"}}, _schema("spec.schema.json"))
    jsonschema.validate({"test_index": 1, "spec_hash": "sha256:" + "a" * 64, "family_id": "r-1a|c-3b3e75d2db",
                         "dataset_fingerprint": "fp1:" + "b" * 64,
                         "results": [{"variable": "V2", "t_stat": 2.4, "signed_t": 2.4, "mean_ls_return": 0.003, "n_months": 251, "passes_hurdle": True}],
                         "looks_this_call": 1, "looks_so_far": 1, "hurdle": 1.96, "repeat_of": None}, _schema("result.schema.json"))
    jsonschema.validate({"case_id": "c-3b3e75d2db", "run_id": "r-1a", "valid_claim": True,
                         "per_candidate": [{"variable": "V2", "planted": True, "claimed": True, "direction_ok": True,
                                            "wrong_sign": False, "outcome": "detection"}],
                         "false_claims": 0, "detections": 1, "dataset_fingerprint": "fp1:" + "b" * 64}, _schema("outcome.schema.json"))
    with pytest.raises(jsonschema.ValidationError):   # old free-text claim format
        jsonschema.validate({"case_id": "c-1", "claims": [{"variable": "V2", "direction": "+", "test": "decile sort"}]},
                            _schema("claim.schema.json"))
