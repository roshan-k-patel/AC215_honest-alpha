"""Defects found by the independent review of the harness, one test each."""

from __future__ import annotations

import json
import re

import pytest
from conftest import Spy, run_harness, stage
from generator.stats import bonferroni_hurdle

from harness.config import HarnessParams, prompt_version
from harness.run_case import interface_run_id
from harness.ti import InterfaceError, TestInterfaceClient

FAMILY_RULE = re.compile(r"^r-[0-9a-f]{12}$")


class Refusing(TestInterfaceClient):
    """The real interface, except that the n-th POST /tests is refused with 422."""

    def __init__(self, http, refuse_at: set[int]):
        super().__init__(http)
        self.refuse_at, self.n = refuse_at, 0

    def post_test(self, spec):
        self.n += 1
        if self.n in self.refuse_at:
            return 422, {"status": "rejected", "errors": ["look cap reached for this run"]}
        return super().post_test(spec)


def test_a_refused_planned_test_stops_the_run_closed(env):
    code, out, run = run_harness(env, ti=Refusing(env.client, {2}))
    assert code == 1 and run["status"] == "failed" and "refused the execution test" in run["error"]
    assert not (out / "claim.json").exists() and run["claim_valid"] is False


def test_a_refused_robustness_check_does_not_count_as_passed(env):
    # five planned tests, then the first robustness check is refused: before the fix the missing
    # check counted as passed and the claim went through
    code, out, run = run_harness(env, ti=Refusing(env.client, {6}))
    assert code == 1 and run["status"] == "failed" and "refused the robustness test" in run["error"]
    assert not (out / "claim.json").exists()


def test_every_test_refused_is_a_failed_run_and_never_a_valid_empty_claim(env):
    code, out, run = run_harness(env, ti=Refusing(env.client, set(range(1, 50))))
    assert code == 1 and run["status"] == "failed" and run["n_claims"] is None and not (out / "claim.json").exists()


def test_each_launch_gets_its_own_family_so_a_retry_starts_from_zero_looks(env):
    code, out, first = run_harness(env, run_id="r-v3dev-harness-x-c-1", pin=False)
    assert code == 0 and FAMILY_RULE.match(first["test_interface_run_id"])
    code, out, second = run_harness(env, run_id="r-v3dev-harness-x-c-1", pin=False)   # the same folder, launched again
    assert code == 0 and second["test_interface_run_id"] != first["test_interface_run_id"]
    assert second["family_id"] == second["test_interface_run_id"] + "|c-0000000001"
    # the second attempt counts only its own looks, and the first attempt's rows are still in the log
    assert second["looks_counted"] == second["looks_so_far"] == first["looks_counted"] == 9
    assert len({r.run_id for r in env.mem.rows}) == 2
    assert first["test_interface_run_id"] != interface_run_id("r-v3dev-harness-x-c-1")


def test_a_relaunch_into_a_used_folder_starts_clean(env):
    code, out, run = run_harness(env, run_id="r-aaaa")
    assert code == 0 and (out / "claim.json").exists()
    (out / "outcome.json").write_text("{}")                    # as the scorer leaves it
    (out / "stages" / "99_stale.json").write_text("{}")
    lines_before = len((out / "transcript.jsonl").read_text().splitlines())
    # launched again with prompts that cannot be loaded: the launch dies before any stage
    with pytest.raises(FileNotFoundError):
        run_harness(env, run_id="r-aaaa", extra=("--prompts-dir", str(env.tmp / "no-such-folder")))
    left = json.loads((out / "run.json").read_text())
    assert left["status"] == "running"                         # never "done" from the earlier attempt
    assert not (out / "claim.json").exists() and not (out / "outcome.json").exists()
    assert not (out / "stages" / "99_stale.json").exists() and not (out / "stages" / "05_robustness.json").exists()
    # a clean relaunch does not append to the earlier transcript
    code, out, run = run_harness(env, run_id="r-aaaa")
    assert code == 0 and len((out / "transcript.jsonl").read_text().splitlines()) == lines_before


def test_a_whole_number_written_as_a_float_is_the_same_test(env):
    def design(payload, attempt):
        return {"tests": [{"variable": h["variable"], "direction": h["direction"],
                           "test": {"kind": "decile_long_short", "n_groups": 10.0}} for h in payload["hypotheses"]]}
    code, out, run = run_harness(env, model=Spy({"design": design}, env.mem))
    assert code == 0
    specs = stage(out, "02_design.json")["specs"]
    assert all(isinstance(s["spec"]["test"]["n_groups"], int) for s in specs)
    claim = json.loads((out / "claim.json").read_text())
    assert all(isinstance(c["test"]["n_groups"], int) for c in claim["claims"])


def test_the_final_bar_counts_looks_another_run_added_to_the_family(env):
    """Research mode: the family is shared across runs. Looks that another run adds after this run's
    last response still raise the bar this run is held to."""
    class OthersLook(TestInterfaceClient):
        def family(self, family_id):
            fam = super().family(family_id)
            count = fam["looks_so_far"] + 40
            return {**fam, "looks_so_far": count, "hurdle": round(bonferroni_hurdle(count), 4)}
    model = Spy({"hypothesis": {"hypotheses": [{"variable": "V5", "direction": "positive", "reason": "marginal signal"}]}})
    code, out, run = run_harness(env, case_id="u-0000000001", run_id="r-0005", ti=OthersLook(env.client),
                                 model=model, extra=("--max-robustness", "0"))
    assert code == 0 and run["hurdle_applied"] == round(bonferroni_hurdle(41), 4) and run["looks_so_far"] == 41
    assert run["n_claims"] == 0 and all(d["passes_final_hurdle"] is False for d in stage(out, "06_conditional.json")["decisions"])


def test_the_output_token_limit_is_a_parameter_in_the_key(env):
    base = HarnessParams()
    capped = HarnessParams.from_env({"HARNESS_MAX_OUTPUT_TOKENS": "4000"})
    assert capped.max_output_tokens == 4000 and base.max_output_tokens is None
    prompts = {r: r for r in ("hypothesis", "design", "audit", "robustness")}
    assert prompt_version(prompts, base) != prompt_version(prompts, capped)
    with pytest.raises(ValueError):
        HarnessParams(max_output_tokens=0)
    _, _, run = run_harness(env)
    assert "max_output_tokens" in run["harness_params"]


def test_the_rationale_says_it_was_written_before_any_test(env):
    sly = {"hypotheses": [{"variable": "V1", "direction": "positive", "reason": "t-stat 14.2 on the holdout"}]}
    code, out, _ = run_harness(env, model=Spy({"hypothesis": sly}, env.mem))
    claim = json.loads((out / "claim.json").read_text())
    assert code == 0 and claim["claims"][0]["rationale"].startswith("Reason given before any test was run: ")
    assert claim["claims"][0]["t_stat"] != 14.2


def test_interface_error_is_raised_for_a_refusal():
    assert issubclass(InterfaceError, RuntimeError)


def test_the_design_step_cannot_drop_a_hypothesis(env):
    """Seen in the first real runs: the design role left one hypothesis untested, in one case the planted
    variable. It now has to plan every hypothesis, and gets one repair attempt."""
    def drops_last(payload, attempt):
        hyps = payload["hypotheses"] if attempt > 1 else payload["hypotheses"][:-1]
        return {"tests": [{"variable": h["variable"], "direction": h["direction"], "test": {"kind": "decile_long_short"}} for h in hyps]}
    spy = Spy({"design": drops_last}, env.mem)
    code, out, run = run_harness(env, model=spy)
    assert code == 0 and len(stage(out, "02_design.json")["specs"]) == 5
    repair = [c["repair"] for c in spy.calls if c["role"] == "design"][1]
    assert "no test planned for V5" in repair["error"]

    def always_drops(payload, attempt):
        return {"tests": [{"variable": h["variable"], "direction": h["direction"], "test": {"kind": "decile_long_short"}}
                          for h in payload["hypotheses"][:-1]]}
    code, out, run = run_harness(env, run_id="r-bbbb", model=Spy({"design": always_drops}, env.mem))
    assert code == 1 and run["status"] == "failed" and env.mem.rows[-1].run_id != "r-bbbb"   # no test of the second run was sent
    # more hypotheses than max_tests: the first max_tests are planned, and that is accepted
    code, out, run = run_harness(env, run_id="r-cccc", extra=("--max-tests", "2"))
    assert code == 0 and [s["spec"]["variables"][0] for s in stage(out, "02_design.json")["specs"]] == ["V1", "V2"]


def test_the_retry_library_is_installed():
    """LiteLLM imports tenacity only when a call fails and it retries. It was missing from the image:
    after a network interruption four runs of one arm ended with an import error where a retry
    was due."""
    import tenacity  # noqa: F401
    from litellm.utils import _get_wrapper_num_retries  # noqa: F401  the retry path is importable


def test_a_run_records_the_test_interface_settings(env):
    _, _, run = run_harness(env)
    assert run["test_interface"] == {"version": run["test_interface"]["version"], "alpha": 0.05, "two_sided": True,
                                     "max_looks_per_run": 20, "holdout_cap": 3, "team_id": "team-t"}
    assert run["test_interface"]["version"]


def test_an_interface_that_does_not_report_its_settings_is_refused(env):
    class Silent(TestInterfaceClient):
        def settings(self):
            raise InterfaceError("the test interface does not report its settings")
    code, out, run = run_harness(env, run_id="r-bbbb", ti=Silent(env.client))
    assert code == 1 and run["status"] == "failed" and "does not report its settings" in run["error"]
    assert not (out / "claim.json").exists() and all(r.run_id != "r-bbbb" for r in env.mem.rows)   # stopped before any test
