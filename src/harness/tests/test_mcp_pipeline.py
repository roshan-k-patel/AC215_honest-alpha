"""Real protocol + real seven-stage pipeline; failures cannot mint claims."""
import json

import pytest
from conftest import run_harness, Spy

from harness.mcp_ti import MCPTestInterfaceClient
from harness.ti import InterfaceError


def client(env, run_id="r-abcd"):
    return MCPTestInterfaceClient(env.client.app.state.mcp, run_id, "c-0000000001")


def test_full_pipeline_over_mcp_keeps_same_ledger_and_evidence(env):
    ti = client(env)
    code, out, record = run_harness(env, run_id="r-abcd", ti=ti, extra=("--net-of-claims", "--direction-rule", "two_sided"))
    assert code == 0 and record["claim_valid"]
    assert record["test_interface"]["transport"] == "mcp"
    assert "get_interface_settings" in record["test_interface"]["tools"]
    assert record["looks_counted"] == sum(row.looks for row in env.mem.rows)
    evidence = json.loads((out / "stages/07_evidence.json").read_text())
    assert len(evidence["candidates"]) == 5
    assert sum(evidence["counts"].values()) == 5
    assert not evidence["holdout_confirmed"]
    assert {r["variable"] for r in evidence["candidates"] if r["claimed"]} == {
        c["variable"] for c in json.loads((out / "claim.json").read_text())["claims"]}


def test_mcp_ledger_failure_stops_without_claim_or_retry(env, monkeypatch):
    def broken_insert(row):
        raise RuntimeError("injected database outage")
    monkeypatch.setattr(env.mem, "insert", broken_insert)
    code, out, record = run_harness(env, run_id="r-abcd", ti=client(env))
    assert code == 1 and not record["claim_valid"]
    assert not (out / "claim.json").exists()
    assert not env.mem.rows
    assert record["stages_done"] == ["hypothesis", "design"]


def test_mcp_refuses_identity_change_before_any_test(env):
    ti = client(env)
    with pytest.raises(InterfaceError, match="different run"):
        ti.post_test({"case_id": "c-0000000001", "run_id": "r-dead"})
    assert not env.mem.rows


def test_missing_final_count_fails_closed(env, monkeypatch):
    ti = client(env)
    monkeypatch.setattr(ti, "family", lambda _: {})
    code, out, record = run_harness(env, run_id="r-abcd", ti=ti)
    assert code == 1 and not (out / "claim.json").exists()
    assert record["looks_counted"] > 0  # preserve paid-for evidence


def test_invalid_audit_over_mcp_preserves_counted_tests_without_claim(env):
    model = Spy(script={"audit": "not JSON"})
    code, out, record = run_harness(env, run_id="r-abcd", ti=client(env), model=model)
    assert code == 1 and record["looks_counted"] == 5
    assert record["role_calls"].count("audit") == 2
    assert not (out / "claim.json").exists()


def test_opened_holdout_closes_direct_mcp_research(env, monkeypatch):
    monkeypatch.setattr(env.mem, 'holdout_looks', lambda _: 1)
    code, out, record = run_harness(env, run_id='r-abcd', ti=client(env))
    # The model cannot sidestep the UI's queue by using its statistical tool.
    assert record['looks_counted'] == 0
    assert all(row.status == 'rejected' and row.looks == 0 for row in env.mem.rows)
    assert code == 1 and not record['claim_valid']
    assert not (out/'claim.json').exists()


def test_holdout_opening_before_final_count_invalidates_claim(env, monkeypatch):
    ti = client(env)
    original = ti.family
    monkeypatch.setattr(ti, 'family', lambda family: {**original(family), 'holdout_looks_used': 1})
    code, out, record = run_harness(env, run_id='r-abcd', ti=ti)
    assert code == 1 and not record['claim_valid']
    assert record['looks_counted'] > 0
    assert not (out/'claim.json').exists()
