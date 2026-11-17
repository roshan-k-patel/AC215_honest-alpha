"""W&B logging of a combination experiment and of the confirmation analysis (mocked). The results
are the public outputs of scripts/factorial_analysis.py and scripts/confirm_analysis.py, written
here by hand in the shape those scripts produce; the scripts' own tests log real outputs."""

import json

import pytest

from scorer import tracking
from tests.test_tracking import fake_wandb  # noqa: F401  (fixture)


def _effect(effect, lo, hi, p):
    return {"effect": effect, "ci95_t": [lo, hi], "ci95_bootstrap": [lo, hi], "p": p, "p_holm": min(1.0, 2 * p), "n_cases": 60,
            "n_cases_dropped": 0, "invalid_runs_left_out": 1, "runs_missing": 0}


def factorial_result():
    def factor(name, fc, det, chosen, branch):
        return {"name": name, "minus": "off", "plus": "on", "baseline_level": -1,
                "outcomes": {"false_claim_all": fc, "false_claim_no_signal": fc, "false_claim_padding": fc, "detection": det},
                "decision": {"chosen": chosen, "branch": branch, "reason": "x", "numbers": {}}}
    return {"status": "exploratory: this does not change the frozen design", "experiment": "screen1", "design_type": "2^(7-2) fraction",
            "n_arms": 32, "n_cases": 60, "decision_rule": "the rule",
            "factors": {"A": factor("conditional check", _effect(-0.12, -0.18, -0.06, 0.0004), _effect(-0.01, -0.04, 0.02, 0.5), 1, 2),
                        "B": factor("reasoning effort", _effect(0.0, -0.02, 0.02, 1.0), _effect(0.0, -0.03, 0.03, 1.0), -1, 4)},
            "arms": [{"tag": "s01", "levels": {"A": -1, "B": -1},
                      "tiers": {"0": {"cases": 20, "valid": 20, "false_claim_runs": 1, "planted": 0, "detections": 0},
                                "4": {"cases": 10, "valid": 9, "false_claim_runs": 6, "planted": 9, "detections": 9}}}]}


def _pair(cid, outcome, group, baseline, role, n=20, b_only=7, p=0.0156):
    return {"id": cid, "role": role, "outcome": outcome, "group": group, "variant": "frozen", "baseline": baseline, "n_pairs": n,
            "variant_rate": 0.05, "baseline_rate": 0.4, "difference": -0.35, "difference_ci95": [-0.55, -0.12], "variant_only": 0,
            "baseline_only": b_only, "both": 1, "neither": n - b_only - 1, "mcnemar_p": p, "pairs_dropped_invalid": 0}


def confirmation_result():
    group = {"valid": 20, "false_claim": {"k": 1, "n": 20, "rate": 0.05, "ci95": [0.001, 0.25]},
             "false_claim_after_holdout": {"k": 0, "n": 20, "rate": 0.0, "ci95": [0.0, 0.17]}, "planted_signals": 20, "signals_found": 18}
    arm = {"cost_usd_per_case": 0.071, "seconds_per_case": 26.0, "groups": {"padding": group}}
    model = {
        "role": "primary", "arms": {"frozen": arm, "free_agent": arm},
        "primary": {"H2": {**_pair("H2", "false_claim", "padding", "free_agent", "primary"), "verdict": "confirmed"}},
        "sensitivity": {"H2": {**_pair("H2", "false_claim", "padding", "free_agent", "primary"), "verdict": "confirmed"}},
        "no_signal": {"frozen_against_5_percent": {"k": 2, "n": 120, "rate": 0.0167, "ci95": [0.002, 0.059], "null_rate": 0.05,
                                                   "p_one_sided": 0.985, "above_null_rate": False},
                      "estimate_frozen_minus_free_agent": _pair("no_signal_estimate", "false_claim", "no_signal", "free_agent", "estimate", n=120, b_only=6, p=0.03)},
        "secondary": [_pair("disciplined_padding", "false_claim", "padding", "free_agent_disciplined", "secondary")],
        "replicate_2": {"H2": {**_pair("H2", "false_claim", "padding", "free_agent", "primary"), "verdict": "confirmed"}},
        "verdict": {"H2": "confirmed", "counts_against_the_design": False, "counts_against_the_need_for_software": False,
                    "checks": {"h2_not_confirmed": False, "frozen_no_signal_rate_above_5_percent": False}},
    }
    return {"plan": "docs/ms3-confirmation-plan.md", "primary_model": "provider/big", "alpha": 0.05,
            "rules": {"null_rate": 0.05, "max_loss_in_signals_found": -0.15, "software_margin": 0.05},
            "cases": {"no_signal": 120, "planted_1_to_3": 120, "padding": 40}, "models": {"provider/big": model},
            "cross_model": [{"variant_model": "provider/small", "baseline_model": "provider/big",
                             "comparisons": [_pair("false_claim_padding", "false_claim", "padding", "free_agent", "secondary")]}]}


def test_a_combination_experiment_is_one_run_keyed_by_factor_and_outcome(fake_wandb):  # noqa: F811
    rid = tracking.log_factorial(factorial_result(), [], tracking.load_settings(offline=True))
    (run,) = fake_wandb.runs
    assert rid == run.id and run.finished and run.kw["job_type"] == "factorial" and run.kw["name"] == "factorial-screen1"
    assert run.kw["config"]["status"].startswith("exploratory") and run.kw["config"]["chosen.A"] == 1 and run.kw["config"]["baseline.B"] == -1
    assert run.summary["factor/A/false_claim_all/effect"] == -0.12 and run.summary["factor/A/false_claim_all/ci95_hi"] == -0.06
    assert run.summary["factor/A/detection/p_holm"] == 1.0 and run.summary["factor/B/chosen"] == -1 and run.summary["factor/B/rule_branch"] == 4
    effects, arms = run.logged[0]["main_effects"], run.logged[0]["arms"]
    assert len(effects.data) == 8 and effects.columns[:5] == ["factor", "name", "minus", "plus", "outcome"]
    assert arms.data[1] == ["s01", json.dumps({"A": -1, "B": -1}), "4", 10, 9, 6, 9, 9]


def test_the_confirmation_is_one_run_with_the_primary_test_and_the_verdict(fake_wandb):  # noqa: F811
    tracking.log_confirmation(confirmation_result(), [], tracking.load_settings(offline=True))
    (run,) = fake_wandb.runs
    assert run.kw["job_type"] == "confirmation" and run.kw["group"] == "confirm" and run.kw["config"]["rule.null_rate"] == 0.05
    assert run.summary["primary/H2/verdict"] == "confirmed" and run.summary["primary/H2/mcnemar_p"] == 0.0156
    assert run.summary["primary/H2/difference_ci95_lo"] == -0.55 and "primary/H2/holm_p" not in run.summary
    assert run.summary["no_signal/frozen/p_one_sided"] == 0.985 and run.summary["no_signal/frozen_minus_free_agent/n_pairs"] == 120
    assert run.summary["verdict/counts_against_the_design"] is False and run.summary["verdict/check/h2_not_confirmed"] is False
    rows = run.logged[0]["comparisons"].data
    assert [r[2] for r in rows] == ["primary", "sensitivity", "estimate", "secondary", "replicate 2", "cross-model"]
    assert rows[-1][:2] == ["provider/small", "provider/big"] and len(run.logged[0]["arms"].data) == 2


@pytest.mark.parametrize("log,result,path", [
    (tracking.log_factorial, factorial_result, ("factors", "A", "name")),
    (tracking.log_confirmation, confirmation_result, ("models", "provider/big", "primary", "H2", "id")),
])
def test_a_payload_that_names_a_variable_or_a_real_signal_is_refused(fake_wandb, log, result, path):  # noqa: F811
    r = result()
    node = r
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = "planted on V7"
    with pytest.raises(tracking.UnsafePayload):
        log(r, [], tracking.load_settings(offline=True))
    node[path[-1]] = "BookLeverage"
    with pytest.raises(tracking.UnsafePayload):
        log(r, ["BookLeverage"], tracking.load_settings(offline=True))
    assert fake_wandb.runs == []
