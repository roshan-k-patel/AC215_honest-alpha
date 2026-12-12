"""Faults after a real service commit must not become accepted research evidence.

Exercise both transports and the full runner, preserving the authoritative log.
The injected faults model stale/misrouted/incomplete responses, not a hostile
database administrator or a claim of protection from a compromised service.
"""
from copy import deepcopy

import pytest

from conftest import run_harness
from harness.mcp_ti import MCPTestInterfaceClient
from harness.ti import InterfaceError, TestInterfaceClient


def client(env, transport):
    if transport == "mcp":
        return MCPTestInterfaceClient(env.client.app.state.mcp, "r-abcd", "c-0000000001")
    return TestInterfaceClient(env.client)


def damage(body, fault):
    if fault == "dataset":
        body["dataset_fingerprint"] = "fp1:" + "f" * 64
    elif fault == "family":
        body["family_id"] = "r-ffff|c-0000000001"
    elif fault == "spec":
        body["spec_hash"] = "sha256:" + "f" * 64
    elif fault == "missing_result":
        body["results"] = []
    elif fault == "wrong_variable":
        body["results"][0]["variable"] = "V999"
    elif fault == "duplicate_result":
        body["results"].append(deepcopy(body["results"][0]))
    elif fault == "nonfinite_statistic":
        body["results"][0]["t_stat"] = float("inf")
        body["results"][0]["signed_t"] = float("inf")
    elif fault == "wrong_sign":
        body["results"][0]["signed_t"] *= -1
    elif fault == "negative_hurdle":
        body["hurdle"] = -1.0
    elif fault == "nonfinite_hurdle":
        body["hurdle"] = float("nan")
    elif fault == "missing_look":
        body["looks_this_call"] = 0
    elif fault == "missing_repeat":
        body["repeat_of"] = "pretend-repeat"
    elif fault == "rewound_count":
        body["looks_so_far"] = 0
    elif fault == "wrong_controls":
        body["net_of"] = ["V999"]
    else:
        raise AssertionError(fault)


@pytest.mark.parametrize("transport", ["rest", "mcp"])
@pytest.mark.parametrize("fault", [
    "dataset", "family", "spec", "missing_result", "wrong_variable",
    "duplicate_result", "nonfinite_statistic", "wrong_sign", "negative_hurdle",
    "nonfinite_hurdle", "missing_look", "missing_repeat", "rewound_count", "wrong_controls",
])
def test_invalid_receipt_stops_after_committed_look(env, monkeypatch, transport, fault):
    ti = client(env, transport)
    original = ti.post_test

    def corrupted(spec):
        code, body = original(spec)
        assert code == 200
        body = deepcopy(body)
        damage(body, fault)
        return code, body

    monkeypatch.setattr(ti, "post_test", corrupted)
    code, out, run = run_harness(env, run_id="r-abcd", ti=ti)
    assert code == 1, f"{fault} incorrectly became a successful investigation"
    assert not run["claim_valid"] and not (out / "claim.json").exists()
    assert sum(row.looks for row in env.mem.rows) == 1  # the committed look survives
    assert run["stages_done"] == ["hypothesis", "design"]  # no automatic replay
    assert "receipt" in run["error"].lower()


@pytest.mark.parametrize("transport", ["rest", "mcp"])
@pytest.mark.parametrize("fault", ["family", "count", "negative_count", "hurdle", "missing_closure", "negative_closure"])
def test_incomplete_final_accounting_cannot_publish_claim(env, monkeypatch, transport, fault):
    ti = client(env, transport)
    original = ti.family

    def corrupted(family):
        body = deepcopy(original(family))
        if fault == "family":
            body["family_id"] = "r-ffff|c-0000000001"
        elif fault in ("count", "negative_count"):
            body["looks_so_far"] = 0 if fault == "count" else -1
        elif fault == "hurdle":
            body["hurdle"] = float("nan")
        elif fault == "missing_closure":
            del body["holdout_looks_used"]
        elif fault == "negative_closure":
            body["holdout_looks_used"] = -1
        return body

    monkeypatch.setattr(ti, "family", corrupted)
    code, out, run = run_harness(env, run_id="r-abcd", ti=ti)
    assert code == 1 and not run["claim_valid"]
    assert not (out / "claim.json").exists()
    assert sum(row.looks for row in env.mem.rows) > 0


@pytest.mark.parametrize("transport", ["rest", "mcp"])
def test_lost_response_preserves_look_and_never_replays(env, monkeypatch, transport):
    ti = client(env, transport)
    original = ti.post_test

    def lost(spec):
        original(spec)
        raise InterfaceError("Injected lost response after commit")

    monkeypatch.setattr(ti, "post_test", lost)
    code, out, run = run_harness(env, run_id="r-abcd", ti=ti)
    assert code == 1 and not run["claim_valid"]
    assert not (out / "claim.json").exists()
    assert sum(row.looks for row in env.mem.rows) == 1


@pytest.mark.parametrize("transport", ["rest", "mcp"])
def test_two_sided_research_refuses_one_sided_service_before_model_calls(env, monkeypatch, transport):
    from dataclasses import replace
    service = env.client.app.state.service
    service.s = replace(service.s, two_sided=False)
    ti = client(env, transport)
    # REST health captures its initial settings; inject the actual changed policy.
    original = ti.settings
    monkeypatch.setattr(ti, "settings", lambda: {**original(), "two_sided": False})
    code, out, run = run_harness(env, run_id="r-abcd", ti=ti, extra=("--direction-rule", "two_sided"))
    assert code == 1 and "two-sided" in run["error"].lower()
    assert run["counts"]["model_calls"] == 0
    assert not env.mem.rows and not (out / "claim.json").exists()
