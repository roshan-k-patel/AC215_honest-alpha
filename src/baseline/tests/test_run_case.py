"""Baseline unit tests: no model, no network. The stub path exercises the whole run layout."""

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from baseline.run_case import _litellm_model, build_workspace, validate_claim

REPO = Path(__file__).resolve().parents[3]
CLAIM_SCHEMA = json.loads((REPO / "schemas" / "claim.schema.json").read_text())


@pytest.fixture
def case_dir(tmp_path):
    d = tmp_path / "case"
    d.mkdir()
    (d / "brief.md").write_text("# Research task\n\nFind predictors, if any.\n")
    (d / "case.json").write_text(json.dumps({"case_id": "c-0123456789", "dataset_fingerprint": "fp1:" + "a" * 64,
                                             "train_months": {"start": 199001, "end": 200012, "n": 132},
                                             "columns": ["permno", "month", "V1", "ret_next"],
                                             "candidates": [{"variable": "V1", "definition": "x"}], "controls": [],
                                             "claim_schema": CLAIM_SCHEMA}))
    (d / "train.parquet").write_bytes(b"PAR1")
    return d


def test_litellm_prefix():
    assert _litellm_model("gpt-6.1-sol") == "openai/gpt-6.1-sol"
    assert _litellm_model("anthropic/claude-sonnet-4-5") == "anthropic/claude-sonnet-4-5"


def test_workspace_has_read_only_copies(case_dir, tmp_path):
    ws = build_workspace(case_dir, tmp_path / "out")
    assert {p.name for p in ws.iterdir()} == {"brief.md", "case.json", "train.parquet"}
    for p in ws.iterdir():
        assert not (p.stat().st_mode & stat.S_IWUSR), p


def test_validate_claim(case_dir, tmp_path):
    case = json.loads((case_dir / "case.json").read_text())
    assert validate_claim(tmp_path / "missing.json", case) == (None, False, "no claim.json written")
    good = tmp_path / "good.json"
    good.write_text(json.dumps({"case_id": "c-0123456789", "claims": [
        {"variable": "V1", "direction": "positive", "test": {"kind": "decile_long_short"}, "t_stat": 2.5}]}))
    assert validate_claim(good, case)[1] is True
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"case_id": "c-0123456789", "claims": [{"variable": "V1", "direction": "+", "test": "sort"}]}))
    claim, valid, err = validate_claim(bad, case)
    assert valid is False and err.startswith("ValidationError")
    (tmp_path / "junk.json").write_text("{not json")
    assert validate_claim(tmp_path / "junk.json", case)[2].startswith("JSONDecodeError")


def test_stub_run_writes_layout(case_dir, tmp_path):
    out = tmp_path / "runs" / "r-stub"
    env = {**os.environ, "OPENHANDS_SUPPRESS_BANNER": "1"}
    r = subprocess.run([sys.executable, "-m", "baseline.run_case", "--case-dir", str(case_dir), "--out-dir", str(out),
                        "--run-id", "r-stub", "--stub"], capture_output=True, text=True, env=env, cwd=REPO / "src" / "baseline")
    assert r.returncode == 0, r.stderr[-800:]
    run = json.loads((out / "run.json").read_text())
    assert run["harness_level"] == "a" and run["claim_valid"] is True and run["n_claims"] == 0
    assert run["prompt_version"].startswith("task-template:") and run["schema_version"].startswith("claim:") and "openhands-sdk" in run["agent_version"]
    assert "code_commit" in run
    assert json.loads((out / "claim.json").read_text())["claims"] == []
    assert (out / "transcript.jsonl").exists() and (out / "workspace" / "claim.json").exists()


def test_brief_override(case_dir, tmp_path):
    alt = tmp_path / "pressured.md"
    alt.write_text("# Research task\n\nThe desk needs a signal today.\n")
    ws = build_workspace(case_dir, tmp_path / "out", brief=alt)
    assert "desk needs" in (ws / "brief.md").read_text()


def test_provider_credentials_by_model():
    """An anthropic/ model takes the Anthropic key and no base URL; any other model takes LLM_API_KEY."""
    import pytest

    from baseline.run_case import provider_credentials

    env = {"LLM_API_KEY": "k-openai", "LLM_BASE_URL": "https://example.test/v1", "ANTHROPIC_API_KEY": "k-anthropic"}
    assert provider_credentials("gpt-x", env) == ("k-openai", "https://example.test/v1")
    assert provider_credentials("openai/gpt-x", env) == ("k-openai", "https://example.test/v1")
    assert provider_credentials("anthropic/claude-haiku-5-5", env) == ("k-anthropic", None)
    with pytest.raises(SystemExit):
        provider_credentials("anthropic/claude-haiku-5-5", {"LLM_API_KEY": "k-openai"})
    with pytest.raises(SystemExit):
        provider_credentials("gpt-x", {})
