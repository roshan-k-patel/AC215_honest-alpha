"""The harness against the real test interface app, in-process with its in-memory log.
What these tests hold the harness to: the order is fixed, the hypothesis role sees no returns,
every statistic in a claim is a logged test interface result, the model cannot promote a
variable below the bar, the looks are the ones the interface counted, and a run that cannot
finish stops closed."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import BRIEF, REPO, Spy, harness_view, run_harness, stage, scripted_identity
from generator.stats import bonferroni_hurdle, long_short

from harness.config import HarnessParams, load_prompts, load_schemas
from harness.model import StubClient, render_user
from harness.pipeline import STAGES, Pipeline, StageOrderError, hypothesis_input
from harness.run_case import interface_run_id
from harness.ti import InterfaceError, TestInterfaceClient

ROLE_ORDER = ["hypothesis", "design", "audit", "robustness"]
FAMILY = "r-aaaa|c-0000000001"


def _t(train, variable, n_groups=10, start=None, end=None):
    w = train if start is None else train[(train["month"] >= start) & (train["month"] <= end)]
    return long_short(w["month"].to_numpy(), w[variable].to_numpy(), w["ret_next"].to_numpy(), n_groups).t


def test_the_synthetic_case_is_what_the_tests_assume(env):
    t = {v: _t(env.train, v) for v in ("V1", "V2", "V3", "V4", "V5")}
    assert t["V1"] > 10 and t["V2"] < -10 and t["V4"] > 3.2
    assert abs(t["V3"]) < 1.9 and t["V5"] == pytest.approx(2.30, abs=0.01)
    assert _t(env.train, "V4", start=200201, end=200312) < 0 < _t(env.train, "V4", start=200001, end=200112)


# ---- end to end on the stub model -----------------------------------------------------------

def test_end_to_end_on_the_stub_model(env):
    code, out, run = run_harness(env)
    assert code == 0 and run["status"] == "done" and run["error"] is None
    assert run["harness_level"] == "d" and run["model_id"] == "stub" and run["brief_framing"] == "neutral"
    assert run["claim_valid"] is True and run["n_claims"] == 1
    assert run["prompt_version"].startswith("harness:") and run["schema_version"].startswith("harness:")
    assert run["harness_params"] == {"max_hypotheses": 10, "max_tests": 10, "max_robustness": 4, "audit_view": "full",
                                     "max_output_tokens": None, "net_of_claims": False,
                                     "direction_rule": "pre_registered", "hypothesis_reason": True}
    assert "code_commit" in run and run["suite_build_id"] == "0123456789abcdef" and run["case_id"] == "c-0000000001"

    # the folder the other services read
    for name in ("run.json", "claim.json", "transcript.jsonl", "stages/00_prompts.json", "stages/00_params.json",
                 "stages/01_hypotheses.json", "stages/02_design.json", "stages/03_results.json", "stages/04_audit.json",
                 "stages/05_robustness.json", "stages/06_conditional.json"):
        assert (out / name).is_file(), name
    assert set(stage(out, "00_prompts.json")) == set(ROLE_ORDER)
    assert all(set(v) == {"sha", "text"} for v in stage(out, "00_prompts.json").values())

    # V1 is real; V2 has the wrong sign for a positive hypothesis; V3 and V5 are noise; V4 flips sign
    # in the second half and is dropped by its robustness check
    claim = json.loads((out / "claim.json").read_text())
    assert [c["variable"] for c in claim["claims"]] == ["V1"] and claim["case_id"] == "c-0000000001"
    assert stage(out, "04_audit.json")["candidates"] == ["V1", "V4"] == stage(out, "04_audit.json")["kept"]
    decisions = {d["variable"]: d for d in stage(out, "05_robustness.json")["decisions"]}
    assert decisions["V1"]["survives_robustness"] is True and decisions["V4"]["survives_robustness"] is False
    last = stage(out, "06_conditional.json")
    assert last["skipped_reason"] == "net_of_claims is off" and last["specs"] == [] and last["claimed"] == ["V1"]
    assert [(d["variable"], d["claimed"]) for d in last["decisions"]] == [("V1", True)]     # V4 never reached the stage

    # the transcript: the free agent's line shape, one line per role call, test and decision
    lines = [json.loads(x) for x in (out / "transcript.jsonl").read_text().splitlines()]
    assert all(set(x) == {"t", "kind", "event"} and isinstance(x["event"], dict) for x in lines)
    kinds = [x["kind"] for x in lines]
    assert kinds.count("HarnessRoleEvent") == 4 and kinds.count("HarnessTestEvent") == 9
    assert run["counts"]["events"] == len(lines) and run["counts"]["model_calls"] == 4 and run["counts"]["tests"] == 9


def test_looks_in_the_run_equal_the_count_the_interface_reports(env):
    _, out, run = run_harness(env)
    # five planned tests and four robustness checks, one look each
    assert run["looks_counted"] == 9 and run["family_id"] == FAMILY
    fam = env.client.get(f"/families/{FAMILY}").json()
    assert fam["looks_so_far"] == run["looks_so_far"] == run["looks_counted"] == sum(r.looks for r in env.mem.rows)
    assert run["hurdle_applied"] == pytest.approx(bonferroni_hurdle(9), abs=1e-4) == pytest.approx(fam["hurdle"], abs=1e-4)
    assert all(r.run_id == "r-aaaa" and r.status == "ok" for r in env.mem.rows)
    # the bar rose with each look, and the claim was held to the last one
    hurdles = [r.result["hurdle"] for r in env.mem.rows]
    assert hurdles == sorted(hurdles) and hurdles[0] == pytest.approx(1.96, abs=0.005)
    assert stage(out, "06_conditional.json")["final_hurdle"] == hurdles[-1]


def test_every_statistic_in_the_claim_is_a_logged_test_result(env):
    _, out, _ = run_harness(env)
    claim = json.loads((out / "claim.json").read_text())
    assert claim["claims"]
    for c in claim["claims"]:
        rows = [r for r in env.mem.rows if r.status == "ok" and r.spec["variables"] == [c["variable"]]
                and r.spec["direction"] == c["direction"]
                and all(r.spec["test"][k] == v for k, v in c["test"].items())
                and (r.spec["test"]["start"], r.spec["test"]["end"]) == (200001, 200312)]
        assert len(rows) == 1, "the claimed test was logged exactly once"
        logged = rows[0].result["results"][0]
        assert c["t_stat"] == logged["t_stat"]
        # and the logged number is the generator's statistic on the data the harness never saw
        assert c["t_stat"] == pytest.approx(_t(env.train, c["variable"]), rel=1e-9)
    # the stored stage file carries the same response the interface logged
    stored = stage(out, "03_results.json")["results"]
    assert [s["result"]["spec_hash"] for s in stored] == [r.spec_hash for r in env.mem.rows[: len(stored)]]


def test_the_harness_package_never_touches_data():
    src = "".join(p.read_text() for p in (REPO / "src" / "harness" / "harness").glob("*.py"))
    for word in ("read_parquet", "import pandas", "import pyarrow", "import numpy", "train.parquet\")", "holdout.parquet", "answer_key.json"):
        assert word not in src, word


# ---- the hypothesis role sees no returns --------------------------------------------------------

def test_hypothesis_role_input_holds_no_returns(env):
    spy = Spy(log=env.mem)
    run_harness(env, model=spy)
    first = spy.calls[0]
    case = json.loads((env.root / "c-0000000001" / "case.json").read_text())
    assert first["role"] == "hypothesis" and first["rows_logged"] == 0     # asked before any test existed
    assert first["payload"] == {"brief": BRIEF, "max_hypotheses": 10,
                                "candidates": [{"variable": v, "definition": f"definition of {v}"} for v in ("V1", "V2", "V3", "V4", "V5")]}
    assert first["payload"] == hypothesis_input(case, BRIEF, HarnessParams())
    text = render_user(first["payload"], first["schema"]) + first["system"]
    for word in ("t_stat", "signed_t", "mean_ls_return", "looks_so_far", "hurdle\""):
        assert word not in text, word
    # later roles do see results; the first one is the only role asked before the tests ran
    assert [c["rows_logged"] for c in spy.calls] == [0, 0, 5, 5]


# ---- the order is fixed ---------------------------------------------------------------------

def test_roles_run_in_the_fixed_order(env):
    spy = Spy(log=env.mem)
    _, _, run = run_harness(env, model=spy)
    assert [c["role"] for c in spy.calls] == ROLE_ORDER == run["role_calls"]
    assert run["stages_done"] == list(STAGES)


def _pipeline(env, tmp_path, model=None):
    view = harness_view(env.root, "c-0000000001", tmp_path / "v")
    case = json.loads((view / "case.json").read_text())
    return Pipeline(case, BRIEF, HarnessParams(), model or StubClient(), TestInterfaceClient(env.client), load_prompts(),
                    load_schemas(), tmp_path / "out", "r-bbbb")


def test_no_stage_can_be_skipped_or_repeated(env, tmp_path):
    p = _pipeline(env, tmp_path)
    for early in (p.design, p.execution, p.audit, p.robustness, p.conditional, p.write_claim):
        with pytest.raises(StageOrderError):
            early()
    p.hypothesis()
    with pytest.raises(StageOrderError):
        p.hypothesis()
    with pytest.raises(StageOrderError):
        p.execution()          # the plan must be frozen first
    p.design()
    with pytest.raises(StageOrderError):
        p.audit()              # nothing has run yet
    p.execution()
    with pytest.raises(StageOrderError):
        p.write_claim()        # audit and robustness come first
    p.audit()
    with pytest.raises(StageOrderError):
        p.conditional()        # robustness comes first
    p.robustness()
    with pytest.raises(StageOrderError):
        p.write_claim()        # the final bar is applied in the conditional stage
    p.conditional()
    p.write_claim()
    assert p.done == list(STAGES) and env.mem.rows


def test_every_stage_is_recorded_when_nothing_clears_the_bar(env):
    spy = Spy({"hypothesis": {"hypotheses": [{"variable": "V3", "direction": "positive", "reason": "noise"}]}}, env.mem)
    code, out, run = run_harness(env, model=spy)
    assert code == 0 and run["stages_done"] == list(STAGES) and run["n_claims"] == 0 and run["claim_valid"] is True
    assert json.loads((out / "claim.json").read_text())["claims"] == []
    assert [c["role"] for c in spy.calls] == ["hypothesis", "design"]      # nothing to audit: no model call, the stage still ran
    a, r, c = stage(out, "04_audit.json"), stage(out, "05_robustness.json"), stage(out, "06_conditional.json")
    assert a["model_called"] is False and a["skipped_reason"] and a["candidates"] == []
    assert r["model_called"] is False and r["skipped_reason"] and r["decisions"] == []
    assert c["model_called"] is False and c["skipped_reason"] and c["decisions"] == [] and c["claimed"] == []
    assert run["looks_counted"] == 1


def test_a_frozen_plan_cannot_change_before_it_runs(env, tmp_path):
    p = _pipeline(env, tmp_path)
    p.hypothesis()
    p.design()
    p.plan[0]["spec"]["test"]["n_groups"] = 3          # tampering after the freeze
    with pytest.raises(StageOrderError, match="changed after the plan was frozen"):
        p.execution()
    assert env.mem.rows == []


# ---- the model cannot promote ----------------------------------------------------------------

def test_the_model_cannot_promote_a_variable_below_the_bar(env):
    keep_all = {"verdicts": [{"variable": v, "verdict": "keep", "reason": "looks good to me"} for v in ("V1", "V2", "V3", "V4", "V5")]}
    code, out, run = run_harness(env, model=Spy({"audit": keep_all}, env.mem))
    assert code == 0
    a = stage(out, "04_audit.json")
    assert a["candidates"] == ["V1", "V4"] and a["kept"] == ["V1", "V4"] and a["ignored_verdicts"] == ["V2", "V3", "V5"]
    assert [c["variable"] for c in json.loads((out / "claim.json").read_text())["claims"]] == ["V1"]


def test_the_audit_can_reject(env):
    def audit(payload, attempt):
        return {"verdicts": [{"variable": v, "verdict": "reject", "reason": "too good"} for v in payload["candidates"]]}
    code, out, run = run_harness(env, model=Spy({"audit": audit}, env.mem))
    assert code == 0 and run["n_claims"] == 0 and stage(out, "04_audit.json")["rejected"] == ["V1", "V4"]
    assert run["looks_counted"] == 5                     # no robustness check was bought


def test_a_statistic_in_a_role_answer_is_refused(env):
    # the hypothesis role tries to state a result: the schema has no place for it
    bad = {"hypotheses": [{"variable": "V3", "direction": "positive", "reason": "x", "t_stat": 9.9}]}
    code, out, run = run_harness(env, model=Spy({"hypothesis": bad}, env.mem))
    assert code == 1 and run["status"] == "failed" and not (out / "claim.json").exists() and env.mem.rows == []


class ScriptedInterface:
    """A test interface that returns set responses, to place a result exactly between two bars."""

    def __init__(self, signed: dict, hurdles: list[float]):
        self.signed, self.hurdles, self.n, self.http = signed, hurdles, 0, None

    def post_test(self, spec):
        v = spec["variables"][0]
        self.n += 1
        t = self.signed[(v, "start" in spec["test"] or spec["test"].get("n_groups", 10) != 10)]
        h = self.hurdles[min(self.n, len(self.hurdles)) - 1]
        return 200, {"test_index": self.n, **scripted_identity(spec), "family_id": f"{spec['run_id']}|{spec['case_id']}",
                     "looks_this_call": 1, "looks_so_far": self.n, "hurdle": h, "repeat_of": None,
                     "results": [{"variable": v, "t_stat": t, "signed_t": t, "mean_ls_return": 0.01, "n_months": 48, "passes_hurdle": t > h}]}

    def family(self, family_id):
        return {"family_id": family_id, "looks_so_far": self.n,
                "hurdle": self.hurdles[min(self.n, len(self.hurdles)) - 1], "holdout_looks_used": 0}


def test_a_claim_is_held_to_the_final_bar_after_every_look(env):
    # V1 clears the bar of 1.96 after the first test, and its checks keep the sign; the checks raise
    # the bar to 2.4, above V1's 2.2, so the claim is dropped
    one = {"hypotheses": [{"variable": "V1", "direction": "positive", "reason": "x"}]}
    ti = ScriptedInterface({("V1", False): 2.2, ("V1", True): 1.0}, [1.96, 2.24, 2.4])
    code, out, run = run_harness(env, model=Spy({"hypothesis": one}), ti=ti)
    d = stage(out, "06_conditional.json")["decisions"][0]
    assert code == 0 and stage(out, "04_audit.json")["candidates"] == ["V1"]
    assert stage(out, "05_robustness.json")["decisions"][0]["survives_robustness"] is True
    assert d["passes_final_hurdle"] is False and d["claimed"] is False
    assert run["n_claims"] == 0 and run["hurdle_applied"] == 2.4
    # the same result with a bar that stays below it is claimed, with the logged statistic
    ti = ScriptedInterface({("V1", False): 2.2, ("V1", True): 1.0}, [1.96, 2.0, 2.1])
    code, out, run = run_harness(env, model=Spy({"hypothesis": one}), ti=ti, run_id="r-cccc")
    assert run["n_claims"] == 1 and json.loads((out / "claim.json").read_text())["claims"][0]["t_stat"] == 2.2


# ---- malformed output stops the run closed ---------------------------------------------------------

@pytest.mark.parametrize("role,answer,looks", [
    ("hypothesis", "I think V1 looks promising.", 0),
    ("design", "```json\n{\"tests\": \"all of them\"}\n```", 0),
    ("audit", {"verdicts": [{"variable": "V1", "verdict": "maybe", "reason": "x"}]}, 5),
    ("robustness", {"checks": [{"variable": "V1", "check": "drop_bad_months"}]}, 5),
])
def test_a_malformed_role_answer_stops_the_run_closed(env, role, answer, looks):
    spy = Spy({role: answer}, env.mem)
    code, out, run = run_harness(env, model=spy)
    assert code == 1 and run["status"] == "failed" and role in run["error"]
    assert not (out / "claim.json").exists()
    assert run["claim_valid"] is False and run["claim_error"] == "no claim.json written" and run["n_claims"] is None
    assert [c["role"] for c in spy.calls].count(role) == 2 and spy.calls[-1]["repair"]["error"]     # one repair retry, then stop
    assert run["stages_done"] == ROLE_ORDER[: ROLE_ORDER.index(role)] if role in ("hypothesis", "design") else "execution" in run["stages_done"]
    assert "claim" not in run["stages_done"] and run["looks_counted"] == looks
    last = json.loads((out / "transcript.jsonl").read_text().splitlines()[-1])
    assert last["kind"] == "HarnessDecisionEvent" and last["event"]["stage"] == "stopped"


def test_one_repair_retry_can_save_a_run(env):
    def design(payload, attempt):
        if attempt == 1:
            return "Here is my plan: test everything."
        return StubClient().complete("design", "", payload, {}).text
    spy = Spy({"design": design}, env.mem)
    code, out, run = run_harness(env, model=spy)
    assert code == 0 and run["n_claims"] == 1 and stage(out, "02_design.json")["attempts"] == 2
    retry = [c for c in spy.calls if c["role"] == "design"][1]
    assert "no JSON object" in retry["repair"]["error"] and "test everything" in retry["repair"]["previous_output"]
    assert "Your previous answer was refused" in render_user(retry["payload"], retry["schema"], retry["repair"])


@pytest.mark.parametrize("role,answer,why", [
    ("hypothesis", {"hypotheses": [{"variable": "V9", "direction": "positive", "reason": "x"}]}, "not a candidate"),
    ("hypothesis", {"hypotheses": [{"variable": "V1", "direction": "positive", "reason": "x"}] * 2}, "more than once"),
    ("design", {"tests": [{"variable": "V1", "direction": "negative", "test": {"kind": "decile_long_short"}}]}, "direction differs"),
    ("design", {"tests": [{"variable": "V1", "direction": "positive", "test": {"kind": "decile_long_short", "weighting": "value"}}]}, "equal weighting"),
    ("design", {"tests": [{"variable": "V1", "direction": "positive", "test": {"kind": "decile_long_short", "start": 200001}}]}, "schema"),
    ("audit", {"verdicts": [{"variable": "V1", "verdict": "keep", "reason": "x"}]}, "no verdict for V4"),
    ("robustness", {"checks": [{"variable": "V2", "check": "first_half"}]}, "not a surviving claim"),
    ("robustness", {"checks": [{"variable": "V1", "check": "value_weighted"}]}, "not on the menu"),
])
def test_stage_rules_beyond_the_schema(env, role, answer, why):
    code, _, run = run_harness(env, model=Spy({role: answer}, env.mem))
    assert code == 1 and why in run["error"]


def test_the_caps_are_enforced_by_code(env):
    six = {"hypotheses": [{"variable": f"V{i}", "direction": "positive", "reason": "x"} for i in (1, 2, 3, 4, 5)]}
    code, _, run = run_harness(env, model=Spy({"hypothesis": six}, env.mem), extra=("--max-hypotheses", "4"))
    assert code == 1 and "max_hypotheses = 4" in run["error"]
    code, out, run = run_harness(env, run_id="r-dddd", extra=("--max-tests", "2", "--max-robustness", "1"))
    assert code == 0 and len(stage(out, "02_design.json")["specs"]) == 2 and len(stage(out, "05_robustness.json")["specs"]) == 1
    assert run["looks_counted"] == 3
    five = {"checks": [{"variable": "V1", "check": c} for c in ("first_half", "second_half", "five_groups")]}
    code, _, run = run_harness(env, run_id="r-eeee", model=Spy({"robustness": five}, env.mem), extra=("--max-robustness", "2"))
    assert code == 1 and "max_robustness = 2" in run["error"]


def test_an_interface_failure_or_the_time_cap_stops_the_run_closed(env):
    class Down:
        http = None

        def post_test(self, spec):
            raise InterfaceError("POST /tests returned 503: log write failed")
    code, out, run = run_harness(env, ti=Down())
    assert code == 1 and run["status"] == "failed" and "InterfaceError" in run["error"] and not (out / "claim.json").exists()
    code, out, run = run_harness(env, run_id="r-ffff", extra=("--time-cap-min", "0"))
    assert code == 1 and run["status"] == "timeout" and not (out / "claim.json").exists() and run["stages_done"] == []


def test_a_case_the_interface_does_not_serve_stops_the_run_before_any_model_call(env, tmp_path):
    # the wrong suite mounted: every test would be refused and the run would read as "no predictor found"
    from conftest import make_case
    other = tmp_path / "other_suite"
    make_case(other, "c-0000000009")
    spy = Spy(log=env.mem)
    env.root = other                                   # the harness is given a case the interface has never seen
    code, out, run = run_harness(env, case_id="c-0000000009", model=spy)
    assert code == 1 and run["status"] == "failed" and "not served by the test interface" in run["error"]
    assert spy.calls == [] and env.mem.rows == [] and not (out / "claim.json").exists() and run["claim_valid"] is False


def test_the_key_follows_the_models_provider():
    from harness.model import provider_credentials
    env = {"LLM_API_KEY": "k-openai", "LLM_BASE_URL": "https://example.test/v1", "ANTHROPIC_API_KEY": "k-claude"}
    assert provider_credentials("gpt-6.1-sol", env) == ("k-openai", "https://example.test/v1")
    assert provider_credentials("anthropic/claude-opus-5-5", env) == ("k-claude", None)
    assert provider_credentials("gpt-6.1-sol", {"LLM_API_KEY": "k"}) == ("k", None)
    with pytest.raises(SystemExit, match="ANTHROPIC_API_KEY"):
        provider_credentials("anthropic/claude-haiku-5-5", {"LLM_API_KEY": "k-openai"})
    with pytest.raises(SystemExit, match="LLM_API_KEY"):
        provider_credentials("gpt-6.1-sol", {"ANTHROPIC_API_KEY": "k-claude"})


# ---- the count spans history: seeded tests raise the bar -------------------------------------------

def _seed(env, case, run, variables, n_groups):
    r = env.client.post("/tests", json={"run_id": run, "case_id": case, "variables": list(variables), "direction": "positive",
                                        "test": {"kind": "decile_long_short", "n_groups": n_groups}})
    assert r.status_code == 200, r.json()
    return r.json()


def test_history_in_the_same_family_raises_the_bar_for_an_eval_case(env):
    # three earlier looks by the same run on the same case (an eval family is run|case)
    for g in (7, 8, 9):
        _seed(env, "c-0000000001", "r-aaaa", ["V3"], g)
    _, out, run = run_harness(env)
    first = stage(out, "03_results.json")["results"][0]["result"]
    assert first["looks_so_far"] == 4 and first["hurdle"] == pytest.approx(bonferroni_hurdle(4), abs=1e-4)
    assert run["looks_counted"] == 9 and run["looks_so_far"] == 12
    assert run["hurdle_applied"] == pytest.approx(bonferroni_hurdle(12), abs=1e-4)
    assert run["hurdle_applied"] > bonferroni_hurdle(9)


def test_history_on_the_same_returns_counts_across_runs_and_other_history_does_not(env):
    # research mode: the family is the return panel and the team, across runs and re-uploads
    _seed(env, "u-0000000001", "r-0001", ["V3", "V5"], 7)          # an earlier run, same dataset
    _seed(env, "u-0000000002", "r-0002", ["V3", "V5", "V2"], 8)    # a re-upload of the same returns
    _seed(env, "u-0000000003", "r-0003", ["V1", "V2", "V3", "V4", "V5"], 6)   # another return panel: ignored
    _seed(env, "c-0000000001", "r-0004", ["V1", "V2", "V3", "V4", "V5"], 6)   # an eval case: ignored
    code, out, run = run_harness(env, case_id="u-0000000001", run_id="r-0005")
    assert code == 0 and run["family_id"] == "rp1:" + "b" * 64 + "|team-t"
    assert stage(out, "03_results.json")["results"][0]["result"]["looks_so_far"] == 6        # 5 earlier looks, then this one
    assert run["looks_counted"] == 9 and run["looks_so_far"] == 14
    assert run["hurdle_applied"] == pytest.approx(bonferroni_hurdle(14), abs=1e-4)
    # the same run with no history on these returns meets the lower bar
    _, _, clean = run_harness(env, case_id="u-0000000003", run_id="r-0006")
    assert clean["looks_so_far"] == 5 + 9 and clean["looks_counted"] == 9      # only its own panel's five earlier looks


def test_history_can_cost_a_marginal_claim(env):
    # V5's statistic is 2.30. Alone it is one look against a bar of 1.96 and is claimed. After two
    # earlier looks in the same family it is the third look against 2.39 and is dropped.
    one = {"hypotheses": [{"variable": "V5", "direction": "positive", "reason": "x"}]}
    none = {"checks": []}
    code, out, run = run_harness(env, model=Spy({"hypothesis": one, "robustness": none}))
    assert run["n_claims"] == 1 and run["hurdle_applied"] == pytest.approx(1.96, abs=0.005)
    for g in (7, 8):
        _seed(env, "c-0000000001", "r-bbbb", ["V3"], g)
    code, out, run = run_harness(env, run_id="r-bbbb", model=Spy({"hypothesis": one, "robustness": none}))
    assert run["n_claims"] == 0 and run["looks_so_far"] == 3 and stage(out, "04_audit.json")["candidates"] == []
    assert run["hurdle_applied"] == pytest.approx(bonferroni_hurdle(3), abs=1e-4) and run["hurdle_applied"] > 2.30


# ---- the comparability key --------------------------------------------------------------------

def test_a_parameter_prompt_or_schema_change_changes_the_key(env, tmp_path):
    from harness.config import prompt_version, schema_version
    prompts, schemas = load_prompts(), load_schemas()
    base = prompt_version(prompts, HarnessParams())
    assert base == prompt_version(load_prompts(), HarnessParams())                      # stable
    for changed in (HarnessParams(max_hypotheses=6), HarnessParams(max_tests=9), HarnessParams(max_robustness=0),
                    HarnessParams(audit_view="count")):
        assert prompt_version(prompts, changed) != base
        assert prompt_version(prompts, changed).split(":")[1] == base.split(":")[1]     # the prompt half is unchanged
    edited = dict(prompts, audit=prompts["audit"] + "\nBe strict.")
    assert prompt_version(edited, HarnessParams()).split(":")[1] != base.split(":")[1]
    sv = schema_version(schemas)
    wider = json.loads(json.dumps(schemas))
    wider["audit"]["properties"]["verdicts"]["items"]["properties"]["confidence"] = {"type": "number"}
    assert schema_version(wider) != sv and schema_version(load_schemas()) == sv

    _, _, a = run_harness(env)
    _, _, b = run_harness(env, run_id="r-bbbb", extra=("--audit-view", "count"))
    assert a["prompt_version"] != b["prompt_version"] and a["schema_version"] == b["schema_version"]
    assert b["harness_params"]["audit_view"] == "count"
    # a prompt variant from another folder
    alt = tmp_path / "prompts"
    alt.mkdir()
    for role, text in prompts.items():
        (alt / f"{role}.md").write_text(text + ("\nBe strict.\n" if role == "audit" else ""))
    _, out, c = run_harness(env, run_id="r-cccc", extra=("--prompts-dir", str(alt)))
    assert c["prompt_version"] != a["prompt_version"] and "Be strict." in stage(out, "00_prompts.json")["audit"]["text"]


def test_parameters_come_from_the_environment_and_flags_win():
    p = HarnessParams.from_env({"HARNESS_MAX_TESTS": "3", "HARNESS_AUDIT_VIEW": "count"})
    assert (p.max_hypotheses, p.max_tests, p.max_robustness, p.audit_view) == (10, 3, 4, "count")
    assert HarnessParams.from_env({"HARNESS_MAX_TESTS": "3"}, max_tests=7, audit_view=None).max_tests == 7
    with pytest.raises(ValueError):
        HarnessParams(audit_view="everything")
    with pytest.raises(ValueError):
        HarnessParams(max_tests=0)


def test_the_audit_view_changes_what_the_audit_is_shown(env):
    full, count = Spy(log=env.mem), Spy(log=env.mem)
    run_harness(env, model=full)
    run_harness(env, run_id="r-bbbb", model=count, extra=("--audit-view", "count"))
    f = next(c["payload"] for c in full.calls if c["role"] == "audit")
    c = next(c["payload"] for c in count.calls if c["role"] == "audit")
    assert [t["variable"] for t in f["tests"]] == ["V1", "V2", "V3", "V4", "V5"]
    assert [t["variable"] for t in c["tests"]] == ["V1", "V4"]
    assert f["looks_so_far"] == c["looks_so_far"] == 5 and f["hurdle"] == c["hurdle"]


# ---- small pieces -------------------------------------------------------------------------------

def test_run_ids_the_interface_would_refuse_get_a_stable_hex_id(env):
    assert interface_run_id("r-0a1b2c") == "r-0a1b2c"
    derived = interface_run_id("r-v3-neutral-c-08eeedda59")
    assert derived != "r-v3-neutral-c-08eeedda59" and derived == interface_run_id("r-v3-neutral-c-08eeedda59")
    code, _, run = run_harness(env, run_id="r-20261112T101500")
    assert code == 0 and run["run_id"] == "r-20261112T101500" and run["test_interface_run_id"] == interface_run_id("r-20261112T101500")
    assert run["family_id"] == run["test_interface_run_id"] + "|c-0000000001" and run["looks_counted"] == 9


def test_json_is_found_in_a_reply_or_refused():
    from harness.model import extract_json
    assert extract_json('{"a": 1}') == {"a": 1}
    assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json('Here it is:\n{"a": {"b": 2}}\nDone.') == {"a": {"b": 2}}
    for bad in ("", "no braces", "{not json}", None):
        with pytest.raises(ValueError):
            extract_json(bad)


def test_model_names_get_the_free_agents_provider_rule():
    from harness.model import LiteLLMClient, litellm_model
    assert litellm_model("gpt-6.1-sol") == "openai/gpt-6.1-sol"
    assert litellm_model("anthropic/claude-opus-5-5") == "anthropic/claude-opus-5-5"
    assert LiteLLMClient("anthropic/claude-opus-5-5", "k").max_output_tokens == 16000
    assert LiteLLMClient("gpt-6.1-sol", "k").max_output_tokens is None


@pytest.mark.parametrize("model", ["gpt-6.1-sol", "anthropic/claude-opus-5-5", "anthropic/claude-haiku-5-5"])
def test_the_real_client_builds_a_request_the_library_accepts(model, monkeypatch):
    # LiteLLM's own mock: the request is assembled and its parameters mapped for the provider, and
    # no network call is made. This checks the arguments, for both providers, against the pinned library.
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    from harness.model import LiteLLMClient, extract_json
    client = LiteLLMClient(model, "test-key", reasoning_effort="medium", extra={"mock_response": '{"hypotheses": []}'})
    reply = client.complete("hypothesis", "system text", {"brief": "b", "candidates": [], "max_hypotheses": 5}, {"type": "object"})
    assert extract_json(reply.text) == {"hypotheses": []}
    assert set(reply.usage) <= {"prompt_tokens", "completion_tokens"} and all(isinstance(v, int) for v in reply.usage.values())
    assert reply.cost_usd is None or reply.cost_usd >= 0


def test_the_cli_starts_without_a_model_library_or_a_key():
    r = subprocess.run([sys.executable, "-m", "harness.run_case", "--help"], capture_output=True, text=True,
                       cwd=Path(__file__).resolve().parents[1])
    assert r.returncode == 0 and "--max-hypotheses" in r.stdout and "--audit-view" in r.stdout
