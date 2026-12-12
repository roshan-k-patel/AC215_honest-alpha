"""Adversarial interpretation: elimination survival must not imply a passed check."""
import json

import pytest
from conftest import stage
from test_conditional import Scripted, _run_scripted


@pytest.mark.parametrize("net,expected", [(1.5, "did_not_pass"), (1.96, "did_not_pass"), (2.5, "passed")])
def test_last_survivor_reports_its_actual_conditional_result(env, net, expected):
    ti = Scripted({"V1": 6.0, "V2": 4.0}, lambda v, others: net if v == "V1" else .5)
    out, run, conditional = _run_scripted(env, ("V1", "V2"), ti)
    claim = json.loads((out / "claim.json").read_text())
    assert [c["variable"] for c in claim["claims"]] == ["V1"]
    assert claim["claims"][0]["t_stat"] == 6.0 and run["looks_counted"] == 4
    evidence = stage(out, "07_evidence.json")
    retained = next(c for c in evidence["candidates"] if c["variable"] == "V1")
    assert retained["conditional_check"] == {"state": expected, "signed_t": net, "hurdle": 1.96,
                                             "net_of": ["V2"], "rounds": 1}
    assert ("last remaining" in retained["reason"]) == (expected == "did_not_pass")
    assert ("did not pass" in claim["claims"][0]["rationale"]) == (expected == "did_not_pass")
    assert conditional["decisions"][0]["claimed"]  # no selection-rule change


@pytest.mark.parametrize("variables,extra", [(("V1",), ("--net-of-claims",)), (("V1", "V2"), ())])
def test_a_skipped_conditional_stage_is_never_described_as_passed(env, variables, extra):
    ti = Scripted({"V1": 6.0, "V2": 4.0}, lambda v, others: 0)
    out, run, _ = _run_scripted(env, variables, ti, extra=extra)
    evidence = stage(out, "07_evidence.json")
    retained = [c for c in evidence["candidates"] if c["claimed"]]
    assert len(retained) == len(variables)
    assert all(c["conditional_check"]["state"] == "not_tested" for c in retained)
    assert all(c["conditional_check"]["signed_t"] is None for c in retained)
    assert all("last remaining" not in c["reason"] for c in retained)
