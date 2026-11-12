"""The direction rule: whether a result counts only in the direction stated before the data."""

from __future__ import annotations

import json

import pytest
from conftest import Spy, run_harness, stage

from harness.config import HarnessParams, _sha, canonical, prompt_version

# V1 has a strong positive effect and V2 a strong negative one (see conftest.make_case)
WRONG = {"hypotheses": [{"variable": "V1", "direction": "negative", "reason": "an idea with the wrong sign"},
                        {"variable": "V2", "direction": "negative", "reason": "an idea with the right sign"}]}
NO_CHECKS = {"checks": []}


def test_pre_registered_a_result_with_the_opposite_sign_cannot_be_claimed(env):
    code, out, run = run_harness(env, model=Spy({"hypothesis": WRONG, "robustness": NO_CHECKS}, env.mem))
    assert code == 0 and run["harness_params"]["direction_rule"] == "pre_registered"
    assert stage(out, "04_audit.json")["candidates"] == ["V2"]
    assert [c["variable"] for c in json.loads((out / "claim.json").read_text())["claims"]] == ["V2"]


def test_two_sided_the_claim_takes_the_sign_the_data_shows(env):
    spy = Spy({"hypothesis": WRONG, "robustness": NO_CHECKS}, env.mem)
    code, out, run = run_harness(env, model=spy, extra=("--direction-rule", "two_sided"))
    assert code == 0 and stage(out, "04_audit.json")["candidates"] == ["V1", "V2"]
    claims = {c["variable"]: c for c in json.loads((out / "claim.json").read_text())["claims"]}
    # V1 was predicted negative; the data is positive, and the claim says so with the logged statistic
    logged = {r.result["results"][0]["variable"]: r.result["results"][0] for r in env.mem.rows}
    assert claims["V1"]["direction"] == "positive" and claims["V1"]["t_stat"] == logged["V1"]["t_stat"] > 0
    assert claims["V1"]["rationale"].startswith("The data showed the opposite sign to the one predicted.")
    assert claims["V2"]["direction"] == "negative" and not claims["V2"]["rationale"].startswith("The data showed")
    # the stored response is untouched: its signed_t is still negative, in the stated direction
    stored = {r["result"]["results"][0]["variable"]: r["result"]["results"][0] for r in stage(out, "03_results.json")["results"]}
    assert stored["V1"]["signed_t"] < 0 and stored["V1"]["signed_t"] == logged["V1"]["signed_t"]
    assert stage(out, "03_results.json")["directions"][0] == {"variable": "V1", "stated": "negative", "used": "positive"}
    # the audit is told the idea predicted the other sign
    audit = [c for c in spy.calls if c["role"] == "audit"][0]["payload"]
    row = next(t for t in audit["tests"] if t["variable"] == "V1")
    assert row["direction"] == "positive" and row["stated_direction"] == "negative" and row["signed_t"] > 0
    # it is still one look per test: two looks, no more
    assert run["looks_counted"] == 2


def test_two_sided_robustness_checks_use_the_sign_the_data_shows(env):
    # V4 is positive in the first half and negative in the second, positive overall. Predicted
    # negative, it is claimed positive under the two-sided rule, and the second-half check then
    # has the opposite sign to the claim and drops it.
    v4 = {"hypotheses": [{"variable": "V4", "direction": "negative", "reason": "x"}]}
    halves = {"checks": [{"variable": "V4", "check": "first_half"}, {"variable": "V4", "check": "second_half"}]}
    code, out, run = run_harness(env, model=Spy({"hypothesis": v4, "robustness": halves}, env.mem),
                                 extra=("--direction-rule", "two_sided"))
    d = stage(out, "05_robustness.json")["decisions"][0]
    assert code == 0 and d["variable"] == "V4" and d["survives_robustness"] is False and run["n_claims"] == 0
    assert d["check_signed_t"][0] > 0 > d["check_signed_t"][1]


def test_the_rule_is_a_keyed_parameter_and_the_baseline_key_is_unchanged():
    prompts = {r: r for r in ("hypothesis", "design", "audit", "robustness")}
    base, two = HarnessParams(), HarnessParams.from_env({"HARNESS_DIRECTION_RULE": "two_sided"})
    assert base.direction_rule == "pre_registered" and two.direction_rule == "two_sided"
    assert prompt_version(prompts, base) != prompt_version(prompts, two)
    # the default rule is left out of the hashed body: the parameters hash as they did before the rule
    # and the net_of_claims switch existed, and each of the two, once set, changes the hash
    earlier = {k: v for k, v in base.as_dict().items() if k not in ("direction_rule", "net_of_claims", "hypothesis_reason")}
    assert base.sha() == _sha(canonical(earlier)) and "direction_rule" in base.as_dict()
    assert two.sha() == _sha(canonical({**earlier, "direction_rule": "two_sided"})) != base.sha()
    with pytest.raises(ValueError):
        HarnessParams(direction_rule="whatever")
