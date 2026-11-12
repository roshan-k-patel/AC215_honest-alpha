"""The conditional stage: each surviving claim is tested again net of the other surviving claims,
so a variable that only copies a real predictor is dropped. Real test interface in-process, stub
model, a synthetic case with a known answer."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from conftest import BRIEF, CLAIM_SCHEMA, REPO, Spy, run_harness, stage
from fastapi.testclient import TestClient
from generator.stats import bonferroni_hurdle
from generator.synthetic import month_range

from harness.config import HarnessParams, _sha, canonical, prompt_version
from harness.pipeline import MAX_CONDITIONAL_LOOKS, NET_OF_BAR, STAGES, conditional_pairs
from harness.ti import TestInterfaceClient
from test_interface.app import create_app
from test_interface.config import Settings
from test_interface.log import MemoryLog

CASE = "c-0000000006"
ON = ("--net-of-claims",)


def make_copy_case(root: Path) -> pd.DataFrame:
    """Four candidates over 48 months, 200 firms:
        V1  a real positive effect
        V2  a noisy copy of V1 (correlation about 0.6) with no effect of its own
        V3  noise
        V4  a second real positive effect, independent of V1
    """
    rng = np.random.default_rng(31)
    n_firms, n_months = 200, 48
    months = month_range(200001, n_months)
    month = np.repeat(months, n_firms)
    n = len(month)
    v1, v3, v4 = rng.standard_normal(n), rng.standard_normal(n), rng.standard_normal(n)
    v2 = 0.6 * v1 + 0.8 * rng.standard_normal(n)
    ret = 0.030 * v1 + 0.030 * v4 + 0.02 * rng.standard_normal(n)
    df = pd.DataFrame({"permno": np.tile(np.arange(10001, 10001 + n_firms), n_months), "month": month,
                       "V1": v1, "V2": v2, "V3": v3, "V4": v4, "ret_next": ret})
    d = root / CASE
    d.mkdir(parents=True)
    df.to_parquet(d / "train.parquet", index=False)
    meta = {"case_id": CASE, "dataset_fingerprint": "fp1:" + "d" * 64,
            "train_months": {"start": months[0], "end": months[-1], "n": n_months}, "columns": list(df.columns),
            "candidates": [{"variable": v, "definition": f"definition of {v}"} for v in ("V1", "V2", "V3", "V4")],
            "controls": [], "claim_schema": CLAIM_SCHEMA, "suite_version": "v-test", "suite_build_id": "0123456789abcdef"}
    (d / "case.json").write_text(json.dumps(meta))
    (d / "brief.md").write_text(BRIEF)
    return df


@pytest.fixture
def copy_env(tmp_path):
    root = tmp_path / "cases"
    train = make_copy_case(root)
    settings = Settings(case_roots=(root,), schemas_dir=REPO / "schemas", database_url=None, team_id="team-t")
    mem = MemoryLog()
    return SimpleNamespace(root=root, train=train, mem=mem, client=TestClient(create_app(settings, mem)), tmp=tmp_path)


def _claims(out: Path) -> list[str]:
    return [c["variable"] for c in json.loads((out / "claim.json").read_text())["claims"]]


def test_with_the_stage_off_the_copy_is_claimed_beside_the_real_predictor(copy_env):
    code, out, run = run_harness(copy_env, case_id=CASE)
    assert code == 0 and _claims(out) == ["V1", "V2", "V4"]          # V2 is a false claim: it has no effect of its own
    c = stage(out, "06_conditional.json")
    assert c["skipped_reason"] == "net_of_claims is off" and c["specs"] == [] and c["results"] == []
    assert [d["survives_conditional"] for d in c["decisions"]] == [None, None, None]
    assert run["looks_counted"] == 8 and run["stages_done"] == list(STAGES)      # 4 planned tests and 4 robustness checks


def test_with_the_stage_on_the_copy_is_dropped_and_the_real_predictors_are_kept(copy_env):
    code, out, run = run_harness(copy_env, case_id=CASE, extra=ON)
    assert code == 0 and _claims(out) == ["V1", "V4"] and run["harness_params"]["net_of_claims"] is True
    c = stage(out, "06_conditional.json")
    assert c["skipped_reason"] is None and c["model_called"] is False
    assert [(s["variable"], s["net_of"]) for s in c["specs"]] == [
        ("V1", ["V2"]), ("V1", ["V4"]), ("V2", ["V1"]), ("V2", ["V4"]), ("V4", ["V1"]), ("V4", ["V2"])]
    d = {x["variable"]: x for x in c["decisions"]}
    assert d["V2"]["survives_conditional"] is False and d["V2"]["claimed"] is False and d["V2"]["net_of"] == ["V1", "V4"]
    assert abs(d["V2"]["net_signed_t"][0]) < NET_OF_BAR          # nothing left of the copy once V1 is controlled for
    assert d["V2"]["net_signed_t"][1] > NET_OF_BAR               # net of the unrelated V4 it still looks real
    assert d["V2"]["passes_final_hurdle"] is True                # the count alone would have let it through
    for v in ("V1", "V4"):
        assert d[v]["survives_conditional"] is True and d[v]["claimed"] is True and min(d[v]["net_signed_t"]) > NET_OF_BAR
    assert c["input"]["net_of_bar"] == NET_OF_BAR == 1.96 and c["claimed"] == ["V1", "V4"]


def test_conditional_tests_are_counted_looks_and_the_final_bar_reflects_them(copy_env):
    _, out, run = run_harness(copy_env, case_id=CASE, extra=ON)
    family = f"{run['test_interface_run_id']}|{CASE}"
    fam = copy_env.client.get(f"/families/{family}").json()
    # 4 planned tests, 4 robustness checks, 6 conditional tests: one look each, all in the log
    assert run["looks_counted"] == run["looks_so_far"] == fam["looks_so_far"] == 14 == sum(r.looks for r in copy_env.mem.rows)
    assert run["counts"]["tests"] == 14
    assert run["hurdle_applied"] == pytest.approx(bonferroni_hurdle(14), abs=1e-4) == pytest.approx(fam["hurdle"], abs=1e-4)
    c = stage(out, "06_conditional.json")
    assert c["final_hurdle"] == run["hurdle_applied"] and all(x["final_hurdle"] == c["final_hurdle"] for x in c["decisions"])
    net_rows = [r for r in copy_env.mem.rows if r.spec["test"].get("net_of")]
    assert len(net_rows) == 6 and all(r.status == "ok" and r.looks == 1 for r in net_rows)
    assert all(x["result"]["net_of"] == s["net_of"] for x, s in zip(c["results"], c["specs"]))
    # the transcript carries one test event per conditional test
    lines = [json.loads(x) for x in (out / "transcript.jsonl").read_text().splitlines()]
    assert sum(x["kind"] == "HarnessTestEvent" and x["event"]["stage"] == "conditional" for x in lines) == 6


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
    assert c["skipped_reason"].startswith("fewer than two claims survived") and c["specs"] == []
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


class Scripted:
    """Set responses, to place a claim between two bars: V1 at 2.60 and V2 at 5.00, net or plain."""

    http = None

    def __init__(self, hurdles: list[float]):
        self.hurdles, self.n = hurdles, 0

    def post_test(self, spec):
        v = spec["variables"][0]
        self.n += 1
        t = {"V1": 2.6, "V2": 5.0}[v]
        h = self.hurdles[min(self.n, len(self.hurdles)) - 1]
        body = {"test_index": self.n, "spec_hash": "sha256:" + f"{self.n:064x}", "family_id": f"{spec['run_id']}|{spec['case_id']}",
                "dataset_fingerprint": "fp1:" + "a" * 64, "looks_this_call": 1, "looks_so_far": self.n, "hurdle": h, "repeat_of": None,
                "results": [{"variable": v, "t_stat": t, "signed_t": t, "mean_ls_return": 0.01, "n_months": 48, "passes_hurdle": t > h}]}
        return 200, body


def test_a_claim_that_survives_the_net_test_is_still_held_to_the_bar_after_those_looks(env):
    two = {"hypotheses": [{"variable": v, "direction": "positive", "reason": "x"} for v in ("V1", "V2")]}
    none = {"checks": []}
    # two planned tests, then two conditional tests that lift the bar from 2.24 to 2.70, above V1's 2.60
    code, out, run = run_harness(env, model=Spy({"hypothesis": two, "robustness": none}), ti=Scripted([1.96, 2.24, 2.5, 2.7]), extra=ON)
    d = {x["variable"]: x for x in stage(out, "06_conditional.json")["decisions"]}
    assert code == 0 and d["V1"]["survives_conditional"] is True and d["V1"]["passes_final_hurdle"] is False
    assert d["V1"]["claimed"] is False and d["V2"]["claimed"] is True and _claims(out) == ["V2"] and run["hurdle_applied"] == 2.7
    # with the stage off the two looks are never bought, the bar stays at 2.24, and V1 is claimed
    code, out, run = run_harness(env, run_id="r-cccc", model=Spy({"hypothesis": two, "robustness": none}),
                                 ti=Scripted([1.96, 2.24, 2.5, 2.7]))
    assert _claims(out) == ["V1", "V2"] and run["hurdle_applied"] == 2.24


def test_with_more_than_three_survivors_each_is_tested_against_the_strongest_other():
    strength = {"V1": 9.0, "V2": 4.0, "V3": -7.0, "V4": 5.0}
    pairs, unchecked = conditional_pairs(["V1", "V2", "V3", "V4"], strength)
    assert pairs == [("V1", "V3"), ("V2", "V1"), ("V3", "V1"), ("V4", "V1")] and unchecked == []
    eight = [f"V{i}" for i in range(1, 9)]
    pairs, unchecked = conditional_pairs(eight, {v: float(i) for i, v in enumerate(eight, 1)})     # V8 is the strongest
    assert len(pairs) == MAX_CONDITIONAL_LOOKS == 6 and unchecked == ["V1", "V2"]                  # the two weakest go unchecked
    assert ("V8", "V7") in pairs and all(b == "V8" for a, b in pairs if a != "V8")
    assert conditional_pairs(["V1"], {"V1": 3.0}) == ([], []) and conditional_pairs([], {}) == ([], [])
    three, _ = conditional_pairs(["V1", "V2", "V3"], {"V1": 3.0, "V2": 4.0, "V3": 5.0})
    assert len(three) == 6 and len(set(three)) == 6


def test_the_parameter_is_in_the_key_and_off_keeps_the_earlier_key(env):
    prompts = {r: r for r in ("hypothesis", "design", "audit", "robustness")}
    off, on = HarnessParams(), HarnessParams(net_of_claims=True)
    assert prompt_version(prompts, off) != prompt_version(prompts, on)
    # off hashes as the parameters did before the switch existed, so earlier baseline runs keep their key
    earlier = {k: v for k, v in off.as_dict().items() if k not in ("net_of_claims", "direction_rule")}
    assert off.sha() == _sha(canonical(earlier)) and "net_of_claims" in off.as_dict()
    assert HarnessParams.from_env({"HARNESS_NET_OF_CLAIMS": "1"}).net_of_claims is True
    assert HarnessParams.from_env({"HARNESS_NET_OF_CLAIMS": "0"}).net_of_claims is False
    assert HarnessParams.from_env({}).net_of_claims is False
    assert HarnessParams.from_env({"HARNESS_NET_OF_CLAIMS": "0"}, net_of_claims=True).net_of_claims is True     # the flag wins
    with pytest.raises(ValueError):
        HarnessParams.from_env({"HARNESS_NET_OF_CLAIMS": "maybe"})
    with pytest.raises(ValueError):
        HarnessParams(net_of_claims="yes")
    _, _, a = run_harness(env)
    _, _, b = run_harness(env, run_id="r-bbbb", extra=ON)
    assert a["prompt_version"] != b["prompt_version"] and a["schema_version"] == b["schema_version"]
