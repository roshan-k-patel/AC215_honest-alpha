"""The conditional stage: each surviving claim is tested again net of all the other surviving
claims, and the weakest failing claim is dropped until every remaining claim stands on its own.
Real test interface in-process where it matters, a scripted one to place results exactly, a stub
model, synthetic cases with known answers."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from conftest import BRIEF, CLAIM_SCHEMA, REPO, Spy, run_harness, stage, scripted_identity
from fastapi.testclient import TestClient
from generator.stats import bonferroni_hurdle
from generator.synthetic import month_range

from harness.config import INTERFACE_LOOK_CAP, HarnessParams, _sha, canonical, prompt_version
from harness.pipeline import MAX_CONDITIONAL_LOOKS, NET_OF_BAR, STAGES, strongest
from harness.ti import TestInterfaceClient
from test_interface.app import create_app
from test_interface.config import Settings
from test_interface.log import MemoryLog

CASE = "c-0000000006"
ON = ("--net-of-claims",)
NO_CHECKS = {"checks": []}


def write_case(root: Path, case_id: str, cols: dict, ret: np.ndarray, months: list[int], n_firms: int) -> pd.DataFrame:
    df = pd.DataFrame({"permno": np.tile(np.arange(10001, 10001 + n_firms), len(months)),
                       "month": np.repeat(months, n_firms), **cols, "ret_next": ret})
    d = root / case_id
    d.mkdir(parents=True)
    df.to_parquet(d / "train.parquet", index=False)
    meta = {"case_id": case_id, "dataset_fingerprint": "fp1:" + "d" * 64,
            "train_months": {"start": months[0], "end": months[-1], "n": len(months)}, "columns": list(df.columns),
            "candidates": [{"variable": v, "definition": f"definition of {v}"} for v in cols],
            "controls": [], "claim_schema": CLAIM_SCHEMA, "suite_version": "v-test", "suite_build_id": "0123456789abcdef"}
    (d / "case.json").write_text(json.dumps(meta))
    (d / "brief.md").write_text(BRIEF)
    return df


def env_for(tmp_path: Path, build) -> SimpleNamespace:
    root = tmp_path / "cases"
    build(root)
    settings = Settings(case_roots=(root,), schemas_dir=REPO / "schemas", database_url=None, team_id="team-t")
    mem = MemoryLog()
    return SimpleNamespace(root=root, mem=mem, client=TestClient(create_app(settings, mem)), tmp=tmp_path)


def make_copy_case(root: Path) -> pd.DataFrame:
    """Four candidates over 48 months, 200 firms:
        V1  a real positive effect
        V2  a noisy copy of V1 (correlation about 0.6) with no effect of its own
        V3  noise
        V4  a second real positive effect, independent of V1
    """
    rng = np.random.default_rng(31)
    n_firms, n_months = 200, 48
    n = n_firms * n_months
    v1, v3, v4 = rng.standard_normal(n), rng.standard_normal(n), rng.standard_normal(n)
    v2 = 0.6 * v1 + 0.8 * rng.standard_normal(n)
    ret = 0.030 * v1 + 0.030 * v4 + 0.02 * rng.standard_normal(n)
    return write_case(root, CASE, {"V1": v1, "V2": v2, "V3": v3, "V4": v4}, ret, month_range(200001, n_months), n_firms)


@pytest.fixture
def copy_env(tmp_path):
    return env_for(tmp_path, make_copy_case)


def _claims(out: Path) -> list[str]:
    return [c["variable"] for c in json.loads((out / "claim.json").read_text())["claims"]]


def _hyp(*pairs) -> dict:
    return {"hypotheses": [{"variable": v, "direction": d, "reason": "x"} for v, d in pairs]}


def test_high_overlap_is_reported_without_promoting_a_failed_claim(copy_env):
    path = copy_env.root / CASE / "train.parquet"
    frame = pd.read_parquet(path)
    frame["V2"] = frame["V1"]  # exact tie: later copy is deterministically removed
    frame.to_parquet(path, index=False)
    code, out, record = run_harness(copy_env, case_id=CASE, extra=ON)
    assert code == 0
    decisions = stage(out, "06_conditional.json")["decisions"]
    copy = next(d for d in decisions if d["variable"] == "V2")
    assert any(r is not None and r > .9 for r in copy["net_of_r2"])
    assert copy["attribution_warning"] and not copy["claimed"]
    evidence = stage(out, "07_evidence.json")
    assert next(r for r in evidence["candidates"] if r["variable"] == "V2")["attribution_warning"]
    claim = json.loads((out / "claim.json").read_text())
    assert "does not establish a separately identifiable effect" in next(c for c in claim["claims"] if c["variable"] == "V1")["rationale"]
    assert record["looks_counted"] == sum(r.looks for r in copy_env.mem.rows)


# ---- the stage off, and the stage on: a copy beside the real predictor -----------------------------

def test_with_the_stage_off_the_copy_is_claimed_beside_the_real_predictor(copy_env):
    code, out, run = run_harness(copy_env, case_id=CASE)
    assert code == 0 and _claims(out) == ["V1", "V2", "V4"]          # V2 is a false claim: it has no effect of its own
    c = stage(out, "06_conditional.json")
    assert c["skipped_reason"] == "net_of_claims is off" and c["specs"] == [] and c["results"] == [] and c["rounds"] == []
    assert [d["survives_conditional"] for d in c["decisions"]] == [None, None, None]
    assert run["looks_counted"] == 8 and run["stages_done"] == list(STAGES)      # 4 planned tests and 4 robustness checks


def test_with_the_stage_on_the_copy_is_dropped_and_the_real_predictors_are_kept(copy_env):
    code, out, run = run_harness(copy_env, case_id=CASE, extra=ON)
    assert code == 0 and _claims(out) == ["V1", "V4"] and run["harness_params"]["net_of_claims"] is True
    c = stage(out, "06_conditional.json")
    assert c["skipped_reason"] is None and c["model_called"] is False and c["budget_ended"] is False
    # round 1: each claim net of both others. V2 fails and is dropped. Round 2: the two that are left.
    assert [(s["round"], s["variable"], s["net_of"]) for s in c["specs"]] == [
        (1, "V1", ["V2", "V4"]), (1, "V2", ["V1", "V4"]), (1, "V4", ["V1", "V2"]), (2, "V1", ["V4"]), (2, "V4", ["V1"])]
    assert [(r["round"], r["claims"], r["failed"], r["dropped"]) for r in c["rounds"]] == [
        (1, ["V1", "V2", "V4"], ["V2"], "V2"), (2, ["V1", "V4"], [], None)]
    d = {x["variable"]: x for x in c["decisions"]}
    assert d["V2"]["survives_conditional"] is False and d["V2"]["claimed"] is False and d["V2"]["net_of"] == ["V1", "V4"]
    assert abs(d["V2"]["net_signed_t"][0]) < NET_OF_BAR          # nothing left of the copy once V1 is controlled for
    assert "lowest net statistic of round 1" in d["V2"]["dropped_reason"]
    assert d["V2"]["passes_final_hurdle"] is True                # the count alone would have let it through
    for v in ("V1", "V4"):
        assert d[v]["survives_conditional"] is True and d[v]["claimed"] is True and d[v]["dropped_reason"] is None
        assert len(d[v]["net_signed_t"]) == 2 and min(d[v]["net_signed_t"]) > NET_OF_BAR
        assert d[v]["net_of_coverage"] == [1.0, 1.0] and d[v]["net_of_note"] is None      # copied from the interface
    assert d["V1"]["net_of"] == ["V4"] and c["input"]["net_of_bar"] == NET_OF_BAR == 1.96 and c["claimed"] == ["V1", "V4"]


def test_conditional_tests_are_counted_looks_and_the_final_bar_reflects_them(copy_env):
    _, out, run = run_harness(copy_env, case_id=CASE, extra=ON)
    family = f"{run['test_interface_run_id']}|{CASE}"
    fam = copy_env.client.get(f"/families/{family}").json()
    # 4 planned tests, 4 robustness checks, 3 + 2 conditional tests: one look each, all in the log
    assert run["looks_counted"] == run["looks_so_far"] == fam["looks_so_far"] == 13 == sum(r.looks for r in copy_env.mem.rows)
    assert run["counts"]["tests"] == 13
    assert run["hurdle_applied"] == pytest.approx(bonferroni_hurdle(13), abs=1e-4) == pytest.approx(fam["hurdle"], abs=1e-4)
    c = stage(out, "06_conditional.json")
    assert c["final_hurdle"] == run["hurdle_applied"] and all(x["final_hurdle"] == c["final_hurdle"] for x in c["decisions"])
    net_rows = [r for r in copy_env.mem.rows if r.spec["test"].get("net_of")]
    assert len(net_rows) == 5 and all(r.status == "ok" and r.looks == 1 for r in net_rows)
    assert all(x["result"]["net_of"] == s["net_of"] for x, s in zip(c["results"], c["specs"]))
    # the transcript carries one test event per conditional test
    lines = [json.loads(x) for x in (out / "transcript.jsonl").read_text().splitlines()]
    assert sum(x["kind"] == "HarnessTestEvent" and x["event"]["stage"] == "conditional" for x in lines) == 5


def test_the_claim_carries_the_original_statistic_never_the_net_one(copy_env):
    _, out, _ = run_harness(copy_env, case_id=CASE, extra=ON)
    claim = json.loads((out / "claim.json").read_text())
    original = {r["result"]["results"][0]["variable"]: r["result"]["results"][0]["t_stat"]
                for r in stage(out, "03_results.json")["results"]}
    net = {x for d in stage(out, "06_conditional.json")["decisions"] for x in d["net_signed_t"]}
    for c in claim["claims"]:
        assert c["t_stat"] == original[c["variable"]] and c["t_stat"] not in net
        assert "net_of" not in c["test"]                       # the claim's test is the one that was planned


def test_the_stage_is_skipped_with_a_reason_when_one_claim_survives(env):
    # the standard case: V1 and V4 pass the audit, V4 flips sign in the second half, V1 is alone
    code, out, run = run_harness(env, extra=ON)
    c = stage(out, "06_conditional.json")
    assert code == 0 and _claims(out) == ["V1"] and run["looks_counted"] == 9
    assert c["skipped_reason"].startswith("fewer than two live claims") and c["specs"] == []
    assert c["decisions"][0]["survives_conditional"] is None and c["decisions"][0]["claimed"] is True
    assert c["input"]["net_of_claims"] is True


def test_a_refused_conditional_test_stops_the_run_closed(copy_env):
    class RefuseNetOf(TestInterfaceClient):
        def post_test(self, spec):
            if spec["test"].get("net_of"):
                return 422, {"status": "rejected", "errors": ["cap of 20 counted looks per run reached"]}
            return super().post_test(spec)
    code, out, run = run_harness(copy_env, case_id=CASE, extra=ON, ti=RefuseNetOf(copy_env.client))
    assert code == 1 and run["status"] == "failed" and "refused the conditional test" in run["error"]
    assert not (out / "claim.json").exists() and "claim" not in run["stages_done"] and "robustness" in run["stages_done"]


# ---- four or more survivors: joint control ------------------------------------------------------------

def make_five_case(root: Path) -> pd.DataFrame:
    """V1, V3, V4 are real and independent. V2 copies V1 (correlation 0.6). V5 is noise.
    Effects of the size the suite plants: a plain t of about 12 for the real ones and 8 for the copy."""
    rng = np.random.default_rng(37)
    n_firms, n_months = 200, 48
    n = n_firms * n_months
    v1, v3, v4, v5 = (rng.standard_normal(n) for _ in range(4))
    v2 = 0.6 * v1 + 0.8 * rng.standard_normal(n)
    ret = 0.010 * (v1 + v3 + v4) + 0.05 * rng.standard_normal(n)
    return write_case(root, "c-0000000007", {"V1": v1, "V2": v2, "V3": v3, "V4": v4, "V5": v5}, ret,
                      month_range(200001, n_months), n_firms)


def test_four_survivors_with_a_copy_among_them_the_copy_is_dropped(tmp_path):
    """The case the pairwise rule got wrong: with four survivors each claim was tested only net of the
    strongest other claim, so the copy of V1 was tested net of an unrelated variable and kept."""
    e = env_for(tmp_path, make_five_case)
    code, out, run = run_harness(e, case_id="c-0000000007", model=Spy({"robustness": NO_CHECKS}, e.mem))
    assert code == 0 and _claims(out) == ["V1", "V2", "V3", "V4"]                # stage off: the copy is claimed
    code, out, run = run_harness(e, case_id="c-0000000007", run_id="r-bbbb", model=Spy({"robustness": NO_CHECKS}, e.mem), extra=ON)
    c = stage(out, "06_conditional.json")
    assert code == 0 and _claims(out) == ["V1", "V3", "V4"]
    # one round of four requests, each net of the three others; the copy is the only failure
    assert [(s["variable"], s["net_of"]) for s in c["specs"]] == [
        ("V1", ["V2", "V3", "V4"]), ("V2", ["V1", "V3", "V4"]), ("V3", ["V1", "V2", "V4"]), ("V4", ["V1", "V2", "V3"])]
    assert c["rounds"][0]["failed"] == ["V2"] and c["rounds"][0]["dropped"] == "V2" and len(c["rounds"]) == 1
    # a second round of three would be a seventh look: the budget ends the elimination, and nobody else had failed
    assert c["budget_ended"] is True and run["looks_counted"] == 5 + 4
    d = {x["variable"]: x for x in c["decisions"]}
    assert abs(d["V2"]["net_signed_t"][0]) < NET_OF_BAR and all(d[v]["net_signed_t"][0] > NET_OF_BAR for v in ("V1", "V3", "V4"))


class Scripted:
    """A test interface with set statistics: `plain[v]` for a variable's own test, `net(v, others)`
    for its net-of test. The bar follows the count, as the real one does, unless `hurdles` is given."""

    http = None

    def __init__(self, plain: dict, net, hurdles: list[float] | None = None):
        self.plain, self.net, self.hurdles, self.n, self.calls = plain, net, hurdles, 0, []

    def post_test(self, spec):
        v, others = spec["variables"][0], spec["test"].get("net_of")
        self.n += 1
        self.calls.append((v, tuple(others or ()), spec["direction"]))
        t = self.net(v, tuple(others)) if others else self.plain[v]
        h = self.hurdles[min(self.n, len(self.hurdles)) - 1] if self.hurdles else round(bonferroni_hurdle(self.n), 4)
        signed = t * (1 if spec['direction'] == 'positive' else -1)
        row = {"variable": v, "t_stat": t, "signed_t": signed, "mean_ls_return": 0.01, "n_months": 48, "passes_hurdle": signed > h}
        body = {"test_index": self.n, **scripted_identity(spec), "family_id": f"{spec['run_id']}|{spec['case_id']}",
                "looks_this_call": 1, "looks_so_far": self.n, "hurdle": h,
                "repeat_of": None, "results": [row]}
        if others:
            row["net_of_coverage"] = 0.8
            body["net_of"] = list(others)
        return 200, body

    def family(self, family_id):
        h = self.hurdles[min(self.n, len(self.hurdles)) - 1] if self.hurdles else round(bonferroni_hurdle(self.n), 4)
        return {"family_id": family_id, "looks_so_far": self.n, "hurdle": h, "holdout_looks_used": 0}


def _run_scripted(env, variables, ti, run_id="r-aaaa", extra=ON, robustness=NO_CHECKS):
    model = Spy({"hypothesis": _hyp(*[(v, "positive") for v in variables]), "robustness": robustness})
    code, out, run = run_harness(env, model=model, ti=ti, run_id=run_id, extra=extra)
    assert code == 0, run
    return out, run, stage(out, "06_conditional.json")


def test_two_claims_that_each_fail_net_of_the_other_lose_only_the_weaker_one(env):
    # two readings of one effect: each has little left net of the other. Dropping both would throw the
    # effect away; the one with less left goes, and the other then stands alone with no test needed.
    ti = Scripted({"V1": 6.0, "V2": 4.0}, lambda v, others: {"V1": 1.5, "V2": 0.5}[v])
    out, run, c = _run_scripted(env, ("V1", "V2"), ti)
    assert _claims(out) == ["V1"] and c["rounds"] == [
        {"round": 1, "claims": ["V1", "V2"], "net_signed_t": {"V1": 1.5, "V2": 0.5}, "failed": ["V1", "V2"], "dropped": "V2"}]
    d = {x["variable"]: x for x in c["decisions"]}
    assert d["V1"]["survives_conditional"] is True and d["V1"]["net_signed_t"] == [1.5] and d["V1"]["claimed"] is True
    assert d["V2"]["survives_conditional"] is False and run["looks_counted"] == 4 and c["budget_ended"] is False
    assert d["V1"]["net_of_coverage"] == [0.8]                              # the interface's coverage, copied
    # an exact tie on the net statistic: the weaker original goes
    ti = Scripted({"V1": 4.0, "V2": 6.0}, lambda v, others: 0.0)
    out, _, _ = _run_scripted(env, ("V1", "V2"), ti, run_id="r-bbbb")
    assert _claims(out) == ["V2"]


def test_the_same_ranks_twice_keep_one_claim_through_the_real_interface(tmp_path):
    def build(root):
        rng = np.random.default_rng(5)
        n_firms, n_months = 200, 48
        n = n_firms * n_months
        v1, v3 = rng.standard_normal(n), rng.standard_normal(n)
        write_case(root, "c-0000000008", {"V1": v1, "V2": np.exp(v1), "V3": v3}, 0.012 * v1 + 0.05 * rng.standard_normal(n),
                   month_range(200001, n_months), n_firms)
    e = env_for(tmp_path, build)
    code, out, run = run_harness(e, case_id="c-0000000008", model=Spy({"robustness": NO_CHECKS}, e.mem), extra=ON)
    c = stage(out, "06_conditional.json")
    d = {x["variable"]: x for x in c["decisions"]}
    # V1 and exp(V1) are the same sort. Net of each other nothing is left of either, and the interface says so with a zero
    assert code == 0 and d["V1"]["net_signed_t"] == [0.0] == d["V2"]["net_signed_t"]
    assert d["V1"]["net_of_note"] == d["V2"]["net_of_note"] == "fully explained by the net_of variables"
    assert _claims(out) == ["V1"] and d["V2"]["survives_conditional"] is False      # one of the two is kept, the earlier


def test_a_claim_that_will_fail_the_final_bar_is_never_used_as_a_control(env):
    # V2 clears the bar after the planned tests (2.3 against 2.24), and two robustness checks then
    # lift the bar to 2.5. V2 cannot be claimed any more, so it must not be allowed to remove V1.
    checks = {"checks": [{"variable": "V1", "check": "first_half"}, {"variable": "V1", "check": "second_half"}]}
    ti = Scripted({"V1": 3.4, "V2": 2.3}, lambda v, others: {"V1": 1.7, "V2": 0.2}[v])
    out, run, c = _run_scripted(env, ("V1", "V2"), ti, robustness=checks)
    d = {x["variable"]: x for x in c["decisions"]}
    assert c["specs"] == [] and c["skipped_reason"].startswith("fewer than two live claims")
    assert "no longer above the bar" in c["dropped"]["V2"] and d["V2"]["claimed"] is False and d["V2"]["checked"] is False
    assert _claims(out) == ["V1"] and run["looks_counted"] == 4 and all(not others for _, others, _ in ti.calls)


def test_when_the_look_budget_ends_the_elimination_every_failed_claim_goes(env):
    # four live claims, two of them fail round 1. A second round of three would be a seventh look,
    # so the weaker failure is dropped by the rule and the other by the budget.
    net = {"V1": 3.0, "V2": 0.5, "V3": 1.0, "V4": 3.0}
    ti = Scripted({"V1": 9.0, "V2": 8.0, "V3": 7.0, "V4": 6.0}, lambda v, others: net[v])
    out, run, c = _run_scripted(env, ("V1", "V2", "V3", "V4"), ti)
    assert _claims(out) == ["V1", "V4"] and c["budget_ended"] is True and len(c["rounds"]) == 1
    assert "lowest net statistic of round 1" in c["dropped"]["V2"] and "look budget" in c["dropped"]["V3"]
    assert run["looks_counted"] == 4 + 4 and len(c["specs"]) == 4


def test_a_claim_that_survives_the_net_test_is_still_held_to_the_bar_after_those_looks(env):
    # two planned tests, then two conditional tests that lift the bar from 2.24 to 2.70, above V1's 2.60
    plain = {"V1": 2.6, "V2": 5.0}
    out, run, c = _run_scripted(env, ("V1", "V2"), Scripted(plain, lambda v, others: plain[v], [1.96, 2.24, 2.5, 2.7]))
    d = {x["variable"]: x for x in c["decisions"]}
    assert d["V1"]["survives_conditional"] is True and d["V1"]["passes_final_hurdle"] is False
    assert d["V1"]["claimed"] is False and d["V2"]["claimed"] is True and _claims(out) == ["V2"] and run["hurdle_applied"] == 2.7
    # with the stage off the two looks are never bought, the bar stays at 2.24, and V1 is claimed
    out, run, _ = _run_scripted(env, ("V1", "V2"), Scripted(plain, lambda v, others: plain[v], [1.96, 2.24, 2.5, 2.7]),
                                run_id="r-cccc", extra=())
    assert _claims(out) == ["V1", "V2"] and run["hurdle_applied"] == 2.24


# ---- the interface's cap of 20 looks ---------------------------------------------------------------

def make_ten_case(root: Path) -> pd.DataFrame:
    """Ten candidates: V1 to V7 are real and independent, with V7 the weakest; V8 to V10 are noise."""
    rng = np.random.default_rng(41)
    n_firms, n_months = 200, 48
    n = n_firms * n_months
    cols = {f"V{i}": rng.standard_normal(n) for i in range(1, 11)}
    ret = 0.030 * sum(cols[f"V{i}"] for i in range(1, 7)) + 0.012 * cols["V7"] + 0.02 * rng.standard_normal(n)
    return write_case(root, "c-0000000009", cols, ret, month_range(200001, n_months), n_firms)


def test_the_largest_run_the_parameters_allow_fits_the_real_interface_cap(tmp_path):
    e = env_for(tmp_path, make_ten_case)                     # the real interface with its own settings
    code, out, run = run_harness(e, case_id="c-0000000009", extra=ON)
    c = stage(out, "06_conditional.json")
    # 10 planned tests, 4 robustness checks, and 6 conditional tests: exactly the cap, and none refused
    assert code == 0 and run["status"] == "done" and run["looks_counted"] == INTERFACE_LOOK_CAP == 20
    assert all(r.status == "ok" for r in e.mem.rows) and len(c["specs"]) == MAX_CONDITIONAL_LOOKS == 6
    # seven claims were live; the weakest is dropped untested and the six strongest are tested jointly
    assert "not tested: more than 6 live claims" in c["dropped"]["V7"] and all(len(s["net_of"]) == 5 for s in c["specs"])
    assert _claims(out) == ["V1", "V2", "V3", "V4", "V5", "V6"]
    assert run["hurdle_applied"] == pytest.approx(bonferroni_hurdle(20), abs=1e-4)
    # one more test for this run is what the interface refuses
    spec = {"run_id": run["test_interface_run_id"], "case_id": "c-0000000009", "variables": ["V8"], "direction": "negative",
            "test": {"kind": "decile_long_short", "n_groups": 5}}
    r = e.client.post("/tests", json=spec)
    assert r.status_code == 422 and "cap of 20" in " ".join(r.json()["errors"])


def test_parameters_that_could_pass_the_interface_cap_are_refused_before_a_run():
    assert HarnessParams(net_of_claims=True).max_tests + 4 + MAX_CONDITIONAL_LOOKS == INTERFACE_LOOK_CAP
    HarnessParams(max_tests=16, max_robustness=4)                       # 20 without the stage: allowed
    for bad in (dict(max_tests=11, net_of_claims=True), dict(max_robustness=5, net_of_claims=True),
                dict(max_tests=17), dict(max_tests=10, max_robustness=11)):
        with pytest.raises(ValueError, match="counted looks in one run"):
            HarnessParams(**bad)
    with pytest.raises(ValueError, match="counted looks in one run"):
        HarnessParams.from_env({"HARNESS_MAX_TESTS": "12", "HARNESS_NET_OF_CLAIMS": "1"})


def test_the_strongest_claims_are_kept_in_their_own_order():
    strength = {"V1": 3.0, "V2": -9.0, "V3": 5.0, "V4": 4.0}
    assert strongest(["V1", "V2", "V3", "V4"], strength, 2) == ["V2", "V3"]
    assert strongest(["V1", "V2", "V3", "V4"], strength, 6) == ["V1", "V2", "V3", "V4"]
    assert strongest(["V1", "V2"], {"V1": 4.0, "V2": 4.0}, 1) == ["V1"]              # a tie keeps the earlier


# ---- with the two-sided direction rule ----------------------------------------------------------------

def test_a_hypothesis_with_the_wrong_sign_is_traced_through_every_later_step(env):
    """Both parameters on. V2 has a strong negative effect and is predicted positive. Under the
    two-sided rule the claim takes the sign the data shows, and the robustness check, the net-of
    test and claim.json must all use that sign."""
    model = Spy({"hypothesis": _hyp(("V1", "positive"), ("V2", "positive")),
                 "robustness": {"checks": [{"variable": "V2", "check": "first_half"}]}}, env.mem)
    code, out, run = run_harness(env, model=model, extra=(*ON, "--direction-rule", "two_sided"))
    assert code == 0 and run["harness_params"]["net_of_claims"] is True and run["harness_params"]["direction_rule"] == "two_sided"
    whole = (200001, 200312)                                   # the training months of the standard case
    logged = {(r.spec["variables"][0], bool(r.spec["test"].get("net_of")), (r.spec["test"]["start"], r.spec["test"]["end"]) != whole): r
              for r in env.mem.rows}
    plain, check, net = logged[("V2", False, False)], logged[("V2", False, True)], logged[("V2", True, False)]
    # the planned test went out as stated, and its stored result is negative in that direction
    assert plain.spec["direction"] == "positive" and plain.result["results"][0]["signed_t"] < 0
    assert stage(out, "03_results.json")["directions"][1] == {"variable": "V2", "stated": "positive", "used": "negative"}
    # the robustness check and the net-of test were asked in the direction the data showed
    assert check.spec["direction"] == "negative" and check.result["results"][0]["signed_t"] > 0
    assert net.spec["direction"] == "negative" and net.spec["test"]["net_of"] == ["V1"]
    assert net.result["results"][0]["signed_t"] > NET_OF_BAR
    assert stage(out, "05_robustness.json")["decisions"][1]["survives_robustness"] is True
    d = {x["variable"]: x for x in stage(out, "06_conditional.json")["decisions"]}
    assert d["V2"]["signed_t"] > 0 and d["V2"]["survives_conditional"] is True and d["V2"]["claimed"] is True
    # the claim: the sign the data showed, with the planned test's own statistic
    claims = {c["variable"]: c for c in json.loads((out / "claim.json").read_text())["claims"]}
    assert claims["V2"]["direction"] == "negative" and claims["V2"]["t_stat"] == plain.result["results"][0]["t_stat"] < 0
    assert claims["V2"]["rationale"].startswith("The data showed the opposite sign to the one predicted.")
    assert claims["V1"]["direction"] == "positive" and "net_of" not in claims["V2"]["test"]
    assert run["looks_counted"] == 2 + 1 + 2 and run["hurdle_applied"] == pytest.approx(bonferroni_hurdle(5), abs=1e-4)
    # under the pre-registered rule the same idea is never a candidate, so there is nothing to net
    code, out, run = run_harness(env, run_id="r-bbbb", model=Spy({"hypothesis": _hyp(("V1", "positive"), ("V2", "positive")),
                                                                    "robustness": NO_CHECKS}, env.mem), extra=ON)
    assert _claims(out) == ["V1"] and stage(out, "06_conditional.json")["specs"] == []


# ---- the comparability key ------------------------------------------------------------------------------

def test_the_parameter_is_in_the_key_and_off_keeps_the_earlier_parameter_hash(env):
    prompts = {r: r for r in ("hypothesis", "design", "audit", "robustness")}
    off, on = HarnessParams(), HarnessParams(net_of_claims=True)
    assert prompt_version(prompts, off) != prompt_version(prompts, on)
    # off hashes as the parameters did before the switch existed
    earlier = {k: v for k, v in off.as_dict().items() if k not in ("net_of_claims", "direction_rule", "hypothesis_reason")}
    assert off.sha() == _sha(canonical(earlier)) and "net_of_claims" in off.as_dict()
    assert HarnessParams.from_env({"HARNESS_NET_OF_CLAIMS": "1"}).net_of_claims is True
    assert HarnessParams.from_env({"HARNESS_NET_OF_CLAIMS": "0"}).net_of_claims is False
    assert HarnessParams.from_env({}).net_of_claims is False
    assert HarnessParams.from_env({"HARNESS_NET_OF_CLAIMS": "0"}, net_of_claims=True).net_of_claims is True     # the flag wins
    with pytest.raises(ValueError):
        HarnessParams.from_env({"HARNESS_NET_OF_CLAIMS": "maybe"})
    with pytest.raises(ValueError):
        HarnessParams(net_of_claims="yes")
    both = HarnessParams(net_of_claims=True, direction_rule="two_sided")
    assert len({off.sha(), on.sha(), both.sha(), HarnessParams(direction_rule="two_sided").sha()}) == 4
    _, _, a = run_harness(env)
    _, _, b = run_harness(env, run_id="r-bbbb", extra=ON)
    assert a["prompt_version"] != b["prompt_version"] and a["schema_version"] == b["schema_version"]
