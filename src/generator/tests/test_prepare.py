"""prepare: a user CSV becomes the eval-case layout (no answer key); bad uploads fail with
every problem listed."""

import json

import numpy as np
import pandas as pd
import pytest

from generator.build import CASE_FILES
from generator.config import load_prepare_spec
from generator.prepare import DatasetError, parse_month, prepare
from generator.synthetic import make_synthetic_panel
from conftest import REPO

SPEC = load_prepare_spec(REPO / "specs" / "prepare_v1.yaml")
TEMPLATE = (REPO / SPEC.brief_template).read_text()
SCHEMA = json.loads((REPO / "schemas" / "claim.schema.json").read_text())


def _upload(tmp_path, mutate=None):
    p = make_synthetic_panel(np.random.default_rng(1), n_firms=80, n_months=48, n_signals=3, start=201001)
    df = p[["permno", "month", "S01", "S02", "S03", "Size", "ret_next"]]
    if mutate:
        df = mutate(df.copy())
    path = tmp_path / "upload.csv"
    df.to_csv(path, index=False)
    (tmp_path / "dict.csv").write_text("variable,definition,role\nS01,First idea.,\nSize,Log size.,control\n")
    (tmp_path / "hyp.yaml").write_text("- {variable: S02, direction: negative, rationale: A story.}\n")
    return path


def _prepare(tmp_path, out="out", **kw):
    return prepare(_upload(tmp_path, kw.pop("mutate", None)), tmp_path / out, SPEC, TEMPLATE, SCHEMA,
                   tmp_path / "dict.csv", tmp_path / "hyp.yaml", **kw)


def test_parse_month_formats():
    got = parse_month(pd.Series(["199001", "1990-02", "1990-3", "1990-04-30", "199013", "junk"]))
    assert got.tolist()[:4] == [199001, 199002, 199003, 199004] and got.iloc[4:].isna().all()


def test_layout_split_and_no_answer_key(tmp_path):
    m = _prepare(tmp_path)
    out, did = tmp_path / "out", m["dataset_id"]
    assert {p.name for p in (out / "cases" / did).iterdir()} == CASE_FILES
    assert not (out / "answer_keys").exists()
    tr = pd.read_parquet(out / "cases" / did / "train.parquet")
    ho = pd.read_parquet(out / "holdout" / did / "holdout.parquet")
    assert list(tr.columns) == ["permno", "month", "V1", "V2", "V3", "Size", "ret_next"]
    assert tr["month"].max() < min(m["split"]["embargo"]) < ho["month"].min()  # embargo month in neither
    case = json.loads((out / "cases" / did / "case.json").read_text())
    assert case["dataset_fingerprint"] == m["dataset_fingerprint"] and did == "u-" + m["dataset_fingerprint"][4:14]
    assert case["hypotheses"] == [{"variable": "V2", "name": "S02", "direction": "negative", "rationale": "A story."}]
    assert "Treat them as ideas to test" in (out / "cases" / did / "brief.md").read_text()


def test_same_data_same_id_and_bytes(tmp_path):
    a, b = _prepare(tmp_path, "a"), _prepare(tmp_path, "b")
    assert a["dataset_fingerprint"] == b["dataset_fingerprint"]
    f = f"cases/{a['dataset_id']}/train.parquet"
    assert (tmp_path / "a" / f).read_bytes() == (tmp_path / "b" / f).read_bytes()


def test_bad_upload_lists_every_problem(tmp_path):
    def mutate(df):
        df["ret_next"] *= 100                      # percent units
        df = df[df["month"] != 201006]            # a gap
        return pd.concat([df, df.iloc[:3]])        # duplicates
    with pytest.raises(DatasetError) as e:
        _prepare(tmp_path, mutate=mutate)
    msg = str(e.value)
    assert "percent" in msg and "not consecutive" in msg and "duplicate" in msg


def test_hypothesis_about_unknown_variable_fails(tmp_path):
    _upload(tmp_path)
    (tmp_path / "hyp.yaml").write_text("- {variable: nope, direction: positive}\n")
    with pytest.raises(DatasetError, match="nope"):
        prepare(tmp_path / "upload.csv", tmp_path / "out", SPEC, TEMPLATE, SCHEMA, tmp_path / "dict.csv",
                tmp_path / "hyp.yaml")


def _upload_dir(tmp_path, manifest):
    import shutil

    from generator.io import sha256_file

    src = _upload(tmp_path)
    d = tmp_path / "uploads" / sha256_file(src)
    d.mkdir(parents=True)
    shutil.copy(src, d / "data.csv")
    shutil.copy(tmp_path / "dict.csv", d / "dictionary.csv")
    (d / "upload_manifest.json").write_text(json.dumps(manifest(sha256_file(src))))
    return d


def test_prepare_from_api_upload_folder(tmp_path):
    from generator.prepare import load_upload

    d = _upload_dir(tmp_path, lambda h: {"dataset_hash": h, "hypotheses": [
        {"variable": "S02", "direction": "negative", "rationale": "From the upload form."}]})
    up = load_upload(d)
    assert up["data"].name == "data.csv" and up["upload"]["dataset_hash"] == d.name
    m = prepare(up["data"], tmp_path / "out", SPEC, TEMPLATE, SCHEMA, up["dictionary"], up["hypotheses"],
                upload=up["upload"])
    assert m["upload"]["dataset_hash"] == d.name and m["n_hypotheses"] == 1


def test_upload_hash_mismatch_fails(tmp_path):
    from generator.prepare import load_upload

    d = _upload_dir(tmp_path, lambda h: {"dataset_hash": "0" * 64})
    with pytest.raises(DatasetError, match="dataset_hash"):
        load_upload(d)


def test_return_panel_id_survives_extra_predictor(tmp_path):
    a = _prepare(tmp_path, "a")
    b = _prepare(tmp_path, "b", mutate=lambda d: d.assign(S04=d["S01"] * 2))
    assert a["return_panel_id"].startswith("rp1:") and a["return_panel_id"] == b["return_panel_id"]
    assert a["dataset_fingerprint"] != b["dataset_fingerprint"]
    case = json.loads((tmp_path / "a" / "cases" / a["dataset_id"] / "case.json").read_text())
    assert case["return_panel_id"] == a["return_panel_id"]
