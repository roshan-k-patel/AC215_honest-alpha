"""Base panel: reading the CZ release format, un-signing, simulated and CRSP returns."""

import json
import zipfile

import numpy as np
import pandas as pd
import pytest

from generator.base import load_base
from generator.base.build_panel import build_base, normalize_signal_doc
from generator.base.returns_crsp import crsp_columns
from generator.base.returns_sim import simulate_returns
from generator.build import build_suite
from generator.config import load_spec
from generator.sanity import run_sanity
from generator.synthetic import make_synthetic_panel
from conftest import REPO, SPEC_PATH, TEST_SEED


@pytest.fixture(scope="module")
def raw_cz(tmp_path_factory):
    """A miniature release in the real format: signed wide CSV in a zip + SignalDoc.csv."""
    d = tmp_path_factory.mktemp("cz")
    rng = np.random.default_rng(5)
    p = make_synthetic_panel(rng, n_firms=200, n_months=150, start=198901)  # starts before the window
    original = p.drop(columns=["ret_next", "prc", "me", "Price", "Size"])   # public file has no CRSP-only signals
    signals = [c for c in original.columns if c not in ("permno", "month")]
    signs = {s: int(rng.choice([-1, 1])) for s in signals}
    signed = original.copy()
    for s in signals:
        signed[s] = signed[s] * signs[s]
    with zipfile.ZipFile(d / "signed_predictors_dl_wide.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("signed_predictors_dl_wide.csv", signed.rename(columns={"month": "yyyymm"}).to_csv(index=False, na_rep=""))  # release header
    pd.DataFrame({
        "Acronym": signals + ["Size"],
        "Authors": "x", "LongDescription": [f"Definition of characteristic {i}" for i in range(len(signals) + 1)],
        "Cat.Form": ["discrete" if s == "S_bin" else "continuous" for s in signals] + ["continuous"],
        "Sign": [signs[s] for s in signals] + [-1],
    }).to_csv(d / "SignalDoc.csv", index=False)
    return d, original, signs


def test_normalize_signal_doc_drops_unsigned():
    raw = pd.DataFrame({"Acronym": ["A", "B"], "Sign": [1, None], "LongDescription": ["a", "b"]})
    doc = normalize_signal_doc(raw)
    assert list(doc["signal"]) == ["A"] and list(doc.columns) == ["signal", "sign", "form", "definition", "category"]


def test_build_base_unsigns_and_simulates(raw_cz, tmp_path):
    raw, original, signs = raw_cz
    spec = load_spec(SPEC_PATH)
    build_base(spec, raw, tmp_path, TEST_SEED)
    base = load_base(tmp_path)
    panel = base.panel
    assert panel["month"].min() == 199001  # 1989 rows dropped by the window
    assert base.meta["returns_source"] == "simulated" and "Size" not in panel.columns
    assert base.signal_doc.loc["S01", "sign"] == signs["S01"]
    merged = panel.merge(original, on=["permno", "month"], suffixes=("", "_orig"))
    np.testing.assert_allclose(merged["S01"], merged["S01_orig"], rtol=1e-6)  # float32 round trip
    assert panel["ret_next"].notna().all()
    # determinism: same seed -> identical file
    build_base(spec, raw, tmp_path / "again", TEST_SEED)
    assert (tmp_path / "panel.parquet").read_bytes() == (tmp_path / "again" / "panel.parquet").read_bytes()


def test_simulated_returns_moments():
    spec = load_spec(SPEC_PATH)
    month = np.repeat(np.arange(600), 2000)
    r = simulate_returns(month, spec.simulation, np.random.default_rng(0))
    by = pd.Series(r).groupby(month)
    assert by.mean().std() == pytest.approx(spec.simulation.market.sd, rel=0.1)
    assert by.std().mean() == pytest.approx(spec.simulation.firm_noise.sd, rel=0.05)
    assert pd.Series(r - by.transform("mean").to_numpy()).kurt() > 1  # fat tails


def test_crsp_columns_lead_and_delisting():
    msf = pd.DataFrame({
        "permno": [1, 1, 1, 2, 2],
        "month": [199011, 199012, 199101, 199012, 199101],
        "ret": [0.01, 0.02, 0.03, 0.05, np.nan],
        "dlret": [np.nan, np.nan, np.nan, np.nan, -0.30],
        "prc": [10.0, -11.0, 12.0, 4.0, 3.0],
        "shrout": [1000, 1000, 1000, 500, 500],
        "exchcd": [1, 1, 1, 3, 3],
    })
    out = crsp_columns(msf).set_index(["permno", "month"])
    assert out.loc[(1, 199011), "ret_next"] == pytest.approx(0.02)
    assert out.loc[(1, 199012), "ret_next"] == pytest.approx(0.03)   # December -> January
    assert np.isnan(out.loc[(1, 199101), "ret_next"])
    assert out.loc[(2, 199012), "ret_next"] == pytest.approx(-0.30)  # missing ret + delisting return
    assert out.loc[(1, 199012), "prc"] == 11.0 and out.loc[(1, 199012), "me"] == pytest.approx(11.0)


def test_suite_builds_from_real_format_base(raw_cz, tmp_path):
    raw, _, _ = raw_cz
    spec = load_spec(SPEC_PATH)
    build_base(spec, raw, tmp_path / "base", TEST_SEED)
    out = tmp_path / "suite"
    template = (REPO / spec.brief.template).read_text()
    schema = json.loads((REPO / "schemas" / "claim.schema.json").read_text())
    build_suite(spec, load_base(tmp_path / "base"), TEST_SEED, template, schema, out, None)
    assert all(run_sanity(out).values())
    oid = json.loads((out / "suite_manifest.json").read_text())["cases"][0]["opaque_id"]
    brief = (out / "cases" / oid / "brief.md").read_text()
    assert "the control variables `bm` and `mom12`" in brief  # size is null until CRSP
