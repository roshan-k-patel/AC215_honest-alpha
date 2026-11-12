"""The confirmation analysis on synthetic run folders written by the tests. No real data.

    cd src/scorer && uv run --frozen pytest -q ../../scripts/test_confirm_analysis.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import confirm_analysis as ca  # noqa: E402

BIG, SMALL = "provider/big-model", "provider/small-model"
BUILDS = {"s1": "aaaaaaaaaaaaaaaa", "s2": "bbbbbbbbbbbbbbbb", "tw": "cccccccccccccccc"}


def write_run(runs: Path, prefix: str, case: str, tier: int, *, valid: bool = True, false_claim: bool = False,
              after: bool | None = None, planted: int = 0, found: int = 0, cost: float = 0.07, seconds: float = 25.0,
              scored: bool = True) -> None:
    d = runs / f"{prefix}{case}"
    d.mkdir(parents=True)
    (d / "run.json").write_text(json.dumps({"run_id": d.name, "case_id": case, "usage": {"cost_usd": cost}, "wall_seconds": seconds}))
    if not scored:
        return
    per = [{"variable": f"V{i + 1}", "planted": True, "claimed": i < found, "outcome": "detection" if i < found else "miss"}
           for i in range(planted)]
    per.append({"variable": "V9", "planted": False, "claimed": false_claim, "outcome": "false_claim" if false_claim else "correct_silence"})
    after = false_claim if after is None else after
    (d / "outcome.json").write_text(json.dumps({
        "case_id": case, "run_id": d.name, "tier": tier, "valid_claim": valid, "suite_build_id": BUILDS[prefix.split("-")[1]],
        "false_claims": int(false_claim) if valid else 0, "detections": found if valid else 0,
        "false_claims_after_holdout": int(after) if valid else 0, "per_candidate": per if valid else []}))


# The cases of two suites: s1 has every tier group, s2 adds no-signal and padding cases.
S1 = [(f"c-n{i:02d}", 0, 0) for i in range(12)] + [(f"c-p{i:02d}", 1 + i % 3, 1) for i in range(10)] + [(f"c-d{i:02d}", 4, 1) for i in range(6)]
S2 = [(f"c-m{i:02d}", 0, 0) for i in range(8)] + [(f"c-e{i:02d}", 4, 1) for i in range(4)]
PADDING = [c for c, t, _ in S1 + S2 if t == 4]            # 10 cases
NO_SIGNAL = [c for c, t, _ in S1 + S2 if t == 0]          # 20 cases
PLANTED = [c for c, t, _ in S1 if t in (1, 2, 3)]         # 10 cases


def write_arm(runs: Path, tag: str, *, false_on=(), invalid=(), missed=(), after_on=(), only_tiers=None, cost=0.07, suites=("s1", "s2")):
    """One arm over both suites. Returns its prefixes."""
    prefixes = []
    for suite, cases in (("s1", S1), ("s2", S2)):
        if suite not in suites:
            continue
        prefix = f"r-{suite}-arm-{tag}-"
        prefixes.append(prefix)
        for case, tier, planted in cases:
            if only_tiers and tier not in only_tiers:
                continue
            write_run(runs, prefix, case, tier, valid=case not in invalid, false_claim=case in false_on,
                      after=(case in after_on) if after_on else None, planted=planted, found=0 if case in missed else planted, cost=cost)
    return prefixes


def base_scenario(runs: Path, *, frozen_false=(), frozen_invalid=(), frozen_missed=("c-p00", "c-p01"), disciplined_false=None) -> dict:
    """The free agent makes a false claim on 6 no-signal cases and on 7 padding cases; the frozen
    design on none; the frozen design misses 2 of the 10 planted signals in tiers 1 to 3."""
    free_false = NO_SIGNAL[:6] + PADDING[:7]
    arms = {
        "free_agent": write_arm(runs, "free", false_on=free_false, after_on=PADDING[:3], cost=0.10),
        "frozen": write_arm(runs, "frozen", false_on=frozen_false, invalid=frozen_invalid, missed=frozen_missed),
        "counting_only": write_arm(runs, "count", false_on=PADDING[:5], only_tiers=(4,)),
        "free_agent_disciplined": write_arm(runs, "disc", false_on=(NO_SIGNAL[:2] + PADDING[:6]) if disciplined_false is None else disciplined_false),
    }
    return {"primary_model": BIG, "models": {BIG: arms}}


def run_analysis(tmp_path: Path, spec: dict, *extra) -> tuple[dict, str]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    arms = tmp_path / "arms.json"
    arms.write_text(json.dumps(spec))
    out = tmp_path / "out"
    assert ca.main(["--arms", str(arms), "--runs-dir", str(tmp_path), "--out-dir", str(out), *extra]) == 0
    return json.loads((out / "results.json").read_text()), (out / "analysis.md").read_text()


# ---- the primary test ------------------------------------------------------------------------------

def test_a_known_difference_gives_the_mcnemar_counts_and_p_worked_by_hand(tmp_path):
    res, md = run_analysis(tmp_path, base_scenario(tmp_path))
    h2 = res["models"][BIG]["primary"]["H2"]
    # 10 padding cases; the free agent has a false claim on 7, the frozen design on none:
    # 7 cases change one way and none the other. Exact two-sided p = 2 * (1/2)^7 = 0.015625.
    assert (h2["n_pairs"], h2["baseline_only"], h2["variant_only"], h2["both"], h2["neither"]) == (10, 7, 0, 0, 3)
    assert h2["mcnemar_p"] == pytest.approx(2 * 0.5 ** 7) and h2["difference"] == -0.7
    assert h2["baseline_rate"] == 0.7 and h2["variant_rate"] == 0.0 and h2["verdict"] == "confirmed"
    assert "holm_p" not in h2                                   # one primary test: nothing to adjust
    assert list(res["models"][BIG]["primary"]) == ["H2"] and res["cases"] == {"no_signal": 20, "planted_1_to_3": 10, "padding": 10}
    assert "| H2: false claims, padding cases, against free agent | 10 | 0.0% | 70.0% | -70.0% |" in md


def test_h2_is_not_confirmed_without_enough_cases_changing_or_in_the_wrong_direction(tmp_path):
    # the frozen design makes a false claim on 3 of the free agent's 7 padding cases: 4 change, p = 0.125
    res, _ = run_analysis(tmp_path / "a", base_scenario(tmp_path / "a", frozen_false=PADDING[:3]))
    h2 = res["models"][BIG]["primary"]["H2"]
    assert (h2["baseline_only"], h2["variant_only"]) == (4, 0) and h2["mcnemar_p"] == 0.125 and h2["verdict"] == "not confirmed"
    v = res["models"][BIG]["verdict"]
    assert v["H2"] == "not confirmed" and v["checks"]["h2_not_confirmed"] and v["counts_against_the_design"]
    # significant in the wrong direction is also "not confirmed", and it counts against the design
    (tmp_path / "b").mkdir()
    spec = {"primary_model": BIG, "models": {BIG: {"free_agent": write_arm(tmp_path / "b", "free"),
                                                   "frozen": write_arm(tmp_path / "b", "frozen", false_on=PADDING[:8])}}}
    res, _ = run_analysis(tmp_path / "b", spec)
    h2 = res["models"][BIG]["primary"]["H2"]
    assert h2["mcnemar_p"] < 0.05 and h2["difference"] == 0.8 and h2["verdict"] == "not confirmed"
    assert res["models"][BIG]["verdict"]["counts_against_the_design"]


# ---- no-signal cases: estimates and the test against 5% ------------------------------------------------

def test_no_signal_cases_are_estimated_and_the_frozen_rate_is_tested_against_five_percent(tmp_path):
    res, md = run_analysis(tmp_path, base_scenario(tmp_path))
    ns = res["models"][BIG]["no_signal"]
    assert ns["rates"]["free_agent"]["k"] == 6 and ns["rates"]["free_agent"]["n"] == 20 and ns["rates"]["frozen"]["k"] == 0
    assert ns["rates"]["free_agent"]["ci95"][0] > 0.1 and ns["rates"]["frozen"]["ci95"] == [0.0, pytest.approx(0.1684, abs=1e-3)]
    est = ns["estimate_frozen_minus_free_agent"]
    assert est["role"] == "estimate" and est["difference"] == -0.3 and est["mcnemar_p"] == pytest.approx(2 * 0.5 ** 6)
    f = ns["frozen_against_5_percent"]
    assert (f["k"], f["n"], f["p_one_sided"], f["above_null_rate"]) == (0, 20, 1.0, False)
    assert "no longer tested against each other" in md and "Frozen design against 5%: 0 of 20" in md
    v = res["models"][BIG]["verdict"]
    assert v["checks"] == {"h2_not_confirmed": False, "frozen_no_signal_rate_above_5_percent": False,
                           "frozen_no_signal_rate_above_free_agent": False, "loss_in_signals_found_worse_than_15_points": True}


def test_a_frozen_no_signal_rate_above_five_percent_counts_against_the_design(tmp_path):
    # 4 of 20: P(X >= 4 | n = 20, p = 0.05) = 0.0159, so the rate is above 5% at the 5% level
    res, _ = run_analysis(tmp_path / "a", base_scenario(tmp_path / "a", frozen_false=NO_SIGNAL[10:14], frozen_missed=()))
    f = res["models"][BIG]["no_signal"]["frozen_against_5_percent"]
    assert f["k"] == 4 and f["p_one_sided"] == pytest.approx(0.015902, abs=1e-5) and f["above_null_rate"] is True
    v = res["models"][BIG]["verdict"]
    assert v["checks"]["frozen_no_signal_rate_above_5_percent"] and not v["checks"]["frozen_no_signal_rate_above_free_agent"]
    assert v["H2"] == "confirmed" and v["counts_against_the_design"] is True
    # 2 of 20 is compatible with 5% (p = 0.26)
    res, _ = run_analysis(tmp_path / "b", base_scenario(tmp_path / "b", frozen_false=NO_SIGNAL[10:12], frozen_missed=()))
    f = res["models"][BIG]["no_signal"]["frozen_against_5_percent"]
    assert f["above_null_rate"] is False and f["p_one_sided"] == pytest.approx(0.2642, abs=1e-3)
    assert res["models"][BIG]["verdict"]["counts_against_the_design"] is False


def test_a_frozen_no_signal_rate_above_the_free_agents_counts_against_the_design(tmp_path):
    spec = {"primary_model": BIG, "models": {BIG: {"free_agent": write_arm(tmp_path, "free", false_on=NO_SIGNAL[:1] + PADDING[:7]),
                                                   "frozen": write_arm(tmp_path, "frozen", false_on=NO_SIGNAL[5:7])}}}
    res, _ = run_analysis(tmp_path, spec)
    v = res["models"][BIG]["verdict"]
    assert v["checks"]["frozen_no_signal_rate_above_free_agent"] and not v["checks"]["frozen_no_signal_rate_above_5_percent"]
    assert v["H2"] == "confirmed" and v["counts_against_the_design"] is True


def test_the_loss_in_planted_signals_found_counts_against_the_design_beyond_fifteen_points(tmp_path):
    # 2 of 10 missed is a loss of 20 points: counts. 1 of 10 is 10 points: does not.
    res, _ = run_analysis(tmp_path / "a", base_scenario(tmp_path / "a"))
    d = next(c for c in res["models"][BIG]["secondary"] if c["id"] == "detection_free_agent_planted_1_to_3")
    assert d["difference"] == -0.2 and res["models"][BIG]["verdict"]["checks"]["loss_in_signals_found_worse_than_15_points"] is True
    res, _ = run_analysis(tmp_path / "b", base_scenario(tmp_path / "b", frozen_missed=("c-p00",)))
    v = res["models"][BIG]["verdict"]
    assert v["checks"]["loss_in_signals_found_worse_than_15_points"] is False and v["counts_against_the_design"] is False
    assert v["numbers"]["signals_found_difference_tiers_1_to_3"] == -0.1


# ---- the need for software ---------------------------------------------------------------------------

def test_the_software_line_takes_each_value_and_always_shows_its_numbers(tmp_path, capsys):
    # the disciplined free agent makes 6 padding false claims against none: a gap of 60 points, p = 0.03 -> no
    res, md = run_analysis(tmp_path / "a", base_scenario(tmp_path / "a"))
    v = res["models"][BIG]["verdict"]
    assert v["counts_against_the_need_for_software"] is False
    assert v["software_numbers"] == {"disciplined_free_agent_rate": 0.6, "frozen_rate": 0.0, "gap": 0.6, "mcnemar_p": 0.03125, "n_pairs": 10}
    assert "Counts against the need for software: no. On 10 padding cases" in md and "60.0%" in v["software_line"]
    # the disciplined free agent makes none either: within 5 points and p = 1 -> yes
    res, md = run_analysis(tmp_path / "b", base_scenario(tmp_path / "b", disciplined_false=()))
    v = res["models"][BIG]["verdict"]
    assert v["counts_against_the_need_for_software"] is True and "Counts against the need for software: yes." in md
    assert "Counts against the need for software: yes." in capsys.readouterr().out
    # one more false claim than the frozen design: 10 points apart, so outside the margin -> no
    res, _ = run_analysis(tmp_path / "c", base_scenario(tmp_path / "c", disciplined_false=PADDING[:1]))
    v = res["models"][BIG]["verdict"]
    assert v["counts_against_the_need_for_software"] is False and v["software_numbers"]["gap"] == 0.1 and v["software_numbers"]["mcnemar_p"] == 1.0
    # the arm was not run: said plainly
    (tmp_path / "d").mkdir()
    spec = {"primary_model": BIG, "models": {BIG: {"free_agent": write_arm(tmp_path / "d", "free", false_on=PADDING[:7]),
                                                   "frozen": write_arm(tmp_path / "d", "frozen")}}}
    res, md = run_analysis(tmp_path / "d", spec)
    assert res["models"][BIG]["verdict"]["counts_against_the_need_for_software"] is None and "not assessed" in md


# ---- invalid runs and the sensitivity analysis -------------------------------------------------------

def test_invalid_runs_are_dropped_and_counted_and_the_sensitivity_analysis_differs(tmp_path):
    # the frozen design stops closed on one padding case where the free agent made a false claim
    res, md = run_analysis(tmp_path, base_scenario(tmp_path, frozen_invalid=(PADDING[0],)))
    m = res["models"][BIG]
    h2, sens = m["primary"]["H2"], m["sensitivity"]["H2"]
    assert (h2["n_pairs"], h2["baseline_only"], h2["pairs_dropped_invalid"]) == (9, 6, 1) and h2["mcnemar_p"] == pytest.approx(2 * 0.5 ** 6)
    assert (sens["n_pairs"], sens["baseline_only"], sens["pairs_dropped_invalid"]) == (10, 7, 0) and sens["mcnemar_p"] == pytest.approx(2 * 0.5 ** 7)
    assert m["arms"]["frozen"]["invalid"] == 1 and m["arms"]["frozen"]["valid"] == 39 and m["arms"]["frozen"]["groups"]["padding"]["valid"] == 9
    assert "Pairs dropped for an invalid run: 1." in md
    # an invalid free agent run drops the pair in both analyses
    (tmp_path / "x").mkdir()
    spec = {"primary_model": BIG, "models": {BIG: {"free_agent": write_arm(tmp_path / "x", "free", false_on=PADDING[:7], invalid=(PADDING[1],)),
                                                   "frozen": write_arm(tmp_path / "x", "frozen")}}}
    res, _ = run_analysis(tmp_path / "x", spec)
    assert res["models"][BIG]["primary"]["H2"]["n_pairs"] == 9 == res["models"][BIG]["sensitivity"]["H2"]["n_pairs"]


# ---- pooling across suites, and each suite on its own -------------------------------------------------

def test_cases_are_pooled_by_tier_across_suites_with_different_build_ids(tmp_path):
    res, md = run_analysis(tmp_path, base_scenario(tmp_path))
    m = res["models"][BIG]
    assert m["arms"]["frozen"]["suite_build_ids"] == [BUILDS["s1"], BUILDS["s2"]] and len(m["arms"]["frozen"]["prefixes"]) == 2
    # pooled: 12 + 8 no-signal cases and 6 + 4 padding cases
    assert m["arms"]["free_agent"]["groups"]["no_signal"]["valid"] == 20 and m["primary"]["H2"]["n_pairs"] == 10
    # each suite on its own
    assert set(m["by_suite"]) == {"s1", "s2"}
    assert m["by_suite"]["s1"]["free_agent"]["no_signal"]["valid"] == 12 and m["by_suite"]["s2"]["free_agent"]["no_signal"]["valid"] == 8
    assert m["by_suite"]["s1"]["free_agent"]["padding"]["false_claim"]["k"] == 6 and m["by_suite"]["s2"]["free_agent"]["padding"]["false_claim"]["k"] == 1
    assert "planted_1_to_3" in m["by_suite"]["s1"]["frozen"] and "planted_1_to_3" not in m["by_suite"]["s2"]["frozen"]
    assert "### Suite s1 on its own" in md and "### Suite s2 on its own" in md
    # the pipeline with counting alone ran padding cases only, and is compared there
    assert set(m["arms"]["counting_only"]["groups"]) == {"padding"}
    cc = next(c for c in m["secondary"] if c["id"] == "conditional_check_padding")
    assert (cc["n_pairs"], cc["baseline_only"], cc["mcnemar_p"]) == (10, 5, 0.0625)


def test_the_secondary_comparisons_and_the_holdout_replay(tmp_path):
    res, md = run_analysis(tmp_path, base_scenario(tmp_path))
    ids = {c["id"]: c for c in res["models"][BIG]["secondary"]}
    assert {"disciplined_no_signal", "disciplined_padding", "conditional_check_padding", "detection_free_agent_planted_1_to_3",
            "detection_free_agent_padding", "detection_free_agent_planted_all", "detection_free_agent_disciplined_planted_all",
            "after_holdout_no_signal", "after_holdout_padding", "after_holdout_all", "false_claim_all_cases"} <= set(ids)
    assert all(c["role"] == "secondary" for c in ids.values()) and "None of these is adjusted" in md
    # after the holdout replay the free agent keeps a false claim on 3 padding cases
    assert ids["after_holdout_padding"]["baseline_only"] == 3 and ids["after_holdout_no_signal"]["baseline_only"] == 0
    assert ids["detection_free_agent_planted_all"]["n_pairs"] == 20 and ids["false_claim_all_cases"]["n_pairs"] == 40
    assert res["models"][BIG]["arms"]["free_agent"]["groups"]["padding"]["false_claim_after_holdout"]["k"] == 3
    planted = res["models"][BIG]["arms"]["frozen"]["groups"]["planted_1_to_3"]
    assert (planted["planted_signals"], planted["signals_found"], planted["cases_all_found"]["k"]) == (10, 8, 8)
    assert res["models"][BIG]["arms"]["free_agent"]["cost_usd_per_case"] == 0.1 and res["models"][BIG]["arms"]["frozen"]["seconds_per_case"] == 25.0


# ---- replicates ----------------------------------------------------------------------------------------

def test_a_second_replicate_gives_agreement_a_robustness_check_and_the_either_run_rate(tmp_path):
    spec = base_scenario(tmp_path)
    # replicate 2 of the free agent: false claims on 5 other no-signal cases and on 6 of the same padding cases
    rep2 = []
    for suite, cases in (("s1", S1), ("s2", S2)):
        prefix = f"r-{suite}-arm-free2-"
        rep2.append(prefix)
        for case, tier, planted in cases:
            write_run(tmp_path, prefix, case, tier, false_claim=case in NO_SIGNAL[4:9] + PADDING[:6], planted=planted, found=planted)
    spec["models"][BIG]["free_agent"] = {"replicates": [spec["models"][BIG]["free_agent"], rep2]}
    res, md = run_analysis(tmp_path, spec)
    m = res["models"][BIG]
    assert m["arms"]["free_agent"]["replicates"] == 2 and m["arms"]["frozen"]["replicates"] == 1
    assert m["primary"]["H2"]["baseline_only"] == 7                     # the primary test uses replicate 1
    r2 = m["replicate_2"]
    assert r2["arms_with_a_second_replicate"] == ["free_agent"] and r2["H2"]["baseline_only"] == 6
    assert r2["no_signal"]["rates"]["free_agent"]["k"] == 5
    # no-signal: replicate 1 flags cases 0..5, replicate 2 flags 4..8 -> they differ on 0..3 and 6..8, and either flags 9
    agree = r2["agreement"]["free_agent"]
    assert agree["0"] == {"cases_valid_in_both": 20, "differ_on_false_claim": 7, "differ_on_detection": 0}
    assert agree["4"]["differ_on_false_claim"] == 1
    either = m["no_signal"]["either_replicate"]
    assert set(either) == {"free_agent"} and (either["free_agent"]["k"], either["free_agent"]["n"]) == (9, 20)
    assert "### Robustness: the second replicate" in md and "A false claim in either of two runs of the same case" in md


# ---- other models ----------------------------------------------------------------------------------------

def test_another_model_is_a_replication_and_is_never_pooled(tmp_path):
    spec = base_scenario(tmp_path)
    spec["models"][SMALL] = {"free_agent": write_arm(tmp_path, "sfree", false_on=NO_SIGNAL[:2] + PADDING[:6], cost=0.004),
                             "frozen": write_arm(tmp_path, "sfrozen", false_on=PADDING[:1], cost=0.002)}
    res, md = run_analysis(tmp_path, spec)
    small = res["models"][SMALL]
    assert small["role"] == "replication" and small["primary"]["H2"]["role"] == "replication" and res["models"][BIG]["role"] == "primary"
    assert small["primary"]["H2"]["n_pairs"] == 10 and small["primary"]["H2"]["baseline_only"] == 5 and res["cases"]["padding"] == 10
    assert res["models"][BIG]["primary"]["H2"]["n_pairs"] == 10                       # the big model's test is untouched
    (cm,) = res["cross_model"]
    assert cm["variant_model"] == SMALL and cm["baseline_model"] == BIG and cm["variant_cost_usd_per_case"] == 0.002
    pad = next(c for c in cm["comparisons"] if c["id"] == "false_claim_padding")
    assert (pad["n_pairs"], pad["baseline_only"], pad["variant_only"]) == (10, 6, 0)
    assert f"## Replication on {SMALL}" in md and f"## The frozen design on {SMALL} against the free agent on {BIG}" in md


# ---- the exploratory tier ------------------------------------------------------------------------------

def test_the_twin_tier_is_left_out_unless_asked_for_and_then_kept_apart(tmp_path):
    spec = base_scenario(tmp_path)
    twin = [(f"c-t{i:02d}", 5 + i % 2, 2) for i in range(4)]
    found = {"frozen": [2, 2, 1, 0], "free": [2, 2, 2, 2]}
    for tag in ("frozen", "free"):
        for (case, tier, planted), k in zip(twin, found[tag]):
            write_run(tmp_path, f"r-tw-arm-{tag}-", case, tier, planted=planted, found=k)
    # a twin case that strays into a registered prefix is left out and counted
    write_run(tmp_path, "r-s1-arm-frozen-", "c-stray", 5, planted=2, found=2)
    res, md = run_analysis(tmp_path / "a", spec, "--runs-dir", str(tmp_path))
    assert not (tmp_path / "a" / "out" / "twin_exploratory.json").exists() and "Exploratory" not in md
    assert res["models"][BIG]["arms"]["frozen"]["left_out_other_tiers"] == 1 and res["cases"] == {"no_signal": 20, "planted_1_to_3": 10, "padding": 10}
    assert "twin" not in json.dumps(res)
    spec["exploratory_twin"] = {BIG: {"frozen": ["r-tw-arm-frozen-"], "free_agent": ["r-tw-arm-free-"]}}
    res2, md = run_analysis(tmp_path / "b", spec, "--runs-dir", str(tmp_path))
    assert res2 == res                                           # the registered result does not change
    tw = json.loads((tmp_path / "b" / "out" / "twin_exploratory.json").read_text())
    f = tw["models"][BIG]["arms"]["frozen"]
    # two signals a case: 8 planted, 5 found; both in 2 cases, one in 1, neither in 1
    assert (f["planted_signals"], f["signals_found"], f["found_both"], f["found_one"], f["found_neither"]) == (8, 5, 2, 1, 1)
    det = next(c for c in tw["models"][BIG]["comparisons"] if c["id"] == "twin_detection_free_agent")
    assert (det["n_pairs"], det["baseline_only"], det["variant_rate"], det["role"]) == (4, 2, 0.5, "exploratory")
    assert "## Exploratory: correlated real signals (new tier, not reviewed by its owner)" in md
    assert md.index("## Exploratory") > md.index("### Primary test") and tw["heading"] == ca.TWIN_HEADING


# ---- inputs, outputs, logging --------------------------------------------------------------------------

def test_the_outputs_hold_no_case_id_and_no_variable_name(tmp_path):
    spec = base_scenario(tmp_path, frozen_invalid=(PADDING[0],))
    spec["exploratory_twin"] = {BIG: {"frozen": ["r-tw-arm-frozen-"]}}
    write_run(tmp_path, "r-tw-arm-frozen-", "c-t00", 5, planted=2, found=1)
    run_analysis(tmp_path, spec)
    for name in ("results.json", "analysis.md", "twin_exploratory.json"):
        text = (tmp_path / "out" / name).read_text()
        assert not re.search(r"\bc-[a-z]\d\d\b", text), name
        assert not re.search(r"\bV\d+\b", text), name


def test_it_refuses_without_an_arms_file_or_when_a_prefix_has_no_scored_run(tmp_path, capsys):
    with pytest.raises(SystemExit, match="no arms file"):
        ca.main(["--arms", str(tmp_path / "missing.json"), "--runs-dir", str(tmp_path)])
    spec = base_scenario(tmp_path)
    write_run(tmp_path, "r-s1-arm-unscored-", "c-n00", 0, scored=False)
    spec["models"][BIG]["free_agent_disciplined"] = ["r-s1-arm-unscored-"]
    arms = tmp_path / "arms.json"
    arms.write_text(json.dumps(spec))
    with pytest.raises(SystemExit, match="r-s1-arm-unscored-"):
        ca.main(["--arms", str(arms), "--runs-dir", str(tmp_path), "--out-dir", str(tmp_path / "out")])
    assert not (tmp_path / "out" / "results.json").exists()
    spec["models"][BIG]["free_agent_disciplined"] = write_arm(tmp_path, "disc2")
    spec["models"][BIG]["typo_arm"] = ["r-x-"]
    arms.write_text(json.dumps(spec))
    with pytest.raises(SystemExit, match="unknown arm"):
        ca.main(["--arms", str(arms), "--runs-dir", str(tmp_path)])
    del spec["models"][BIG]["typo_arm"], spec["primary_model"]
    arms.write_text(json.dumps(spec))
    with pytest.raises(SystemExit, match="primary"):
        ca.main(["--arms", str(arms), "--runs-dir", str(tmp_path)])
    # an unscored run folder beside scored ones is counted, and the counts are printed
    write_run(tmp_path, spec["models"][BIG]["frozen"][0], "c-late", 0, scored=False)
    assert ca.main(["--arms", str(arms), "--runs-dir", str(tmp_path), "--out-dir", str(tmp_path / "out"), "--primary-model", BIG]) == 0
    printed = capsys.readouterr().out
    assert re.search(r"frozen\s+found\s+41\s+scored\s+40\s+invalid\s+0\s+unscored\s+1", printed) and "H2: confirmed" in printed


def test_both_shapes_of_the_arms_file_are_read(tmp_path):
    nested = base_scenario(tmp_path)
    flat = {"primary_model": BIG, "arms": [{"arm": arm, "model": BIG, "prefixes": prefixes} for arm, prefixes in nested["models"][BIG].items()]}
    flat["arms"][0] = {"arm": "free_agent", "model": BIG, "replicates": [nested["models"][BIG]["free_agent"]]}
    a, _ = run_analysis(tmp_path / "a", nested, "--runs-dir", str(tmp_path))
    b, _ = run_analysis(tmp_path / "b", flat, "--runs-dir", str(tmp_path))
    assert a == b


def test_the_reference_count_of_the_mechanical_rule_is_printed_when_given(tmp_path, capsys):
    ref = tmp_path / "validity.json"
    ref.write_text(json.dumps({"suites": {"s1": {"tier0": {"bonferroni_rule": {"false_claim_cases": 1, "cases": 12}, "report_best": {"false_claim_cases": 5, "cases": 12}}},
                                          "s2": {"tier0": {"bonferroni_rule": {"false_claim_cases": 0, "cases": 8}}}}}))
    res, md = run_analysis(tmp_path, base_scenario(tmp_path), "--reference", str(ref))
    assert res["reference_bonferroni_rule_no_signal"] == {"false_claim_cases": 1, "cases": 20, "rate": 0.05, "source": "validity.json"}
    assert "the mechanical Bonferroni rule gives a false claim on 1 of 20 no-signal cases" in md
    assert "reference, mechanical Bonferroni rule on no-signal cases: 1 of 20" in capsys.readouterr().out
    # a file in another shape is skipped with a message, and the analysis still runs
    ref.write_text(json.dumps({"something": "else"}))
    res, _ = run_analysis(tmp_path / "again", base_scenario(tmp_path / "again"), "--reference", str(ref))
    assert "reference_bonferroni_rule_no_signal" not in res and "it is skipped" in capsys.readouterr().out


class _Table:
    def __init__(self, columns, data):
        self.columns, self.data = columns, data


class _Run:
    id = "fake1"

    def __init__(self, kw):
        self.kw, self.summary, self.logged, self.finished = kw, {}, [], False

    def log(self, d):
        self.logged.append(d)

    def finish(self):
        self.finished = True


class _Wandb:
    Table = _Table

    def __init__(self):
        self.runs = []

    def init(self, **kw):
        self.runs.append(_Run(kw))
        return self.runs[-1]


def test_the_confirmation_is_logged_as_one_wandb_run_with_nothing_from_a_case(tmp_path, monkeypatch):
    from scorer import tracking

    fake = _Wandb()
    monkeypatch.setattr(tracking, "_wandb", lambda: fake)
    monkeypatch.setattr(tracking, "SECRET_FILES", ())
    for k in ("WANDB_ENTITY", "WANDB_MODE", "WANDB_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("WANDB_PROJECT", "honest-alpha-test")
    monkeypatch.setenv("WANDB_DIR", str(tmp_path / "wandb"))
    spec = base_scenario(tmp_path)
    spec["models"][SMALL] = {"free_agent": write_arm(tmp_path, "sfree", false_on=PADDING[:6]), "frozen": write_arm(tmp_path, "sfrozen")}
    res, _ = run_analysis(tmp_path, spec, "--wandb-offline")
    (run,) = fake.runs
    assert run.kw["mode"] == "offline" and run.kw["job_type"] == "confirmation" and run.kw["group"] == "confirm" and run.finished
    assert run.summary["primary/H2/verdict"] == "confirmed" and run.summary["primary/H2/mcnemar_p"] == pytest.approx(2 * 0.5 ** 7)
    assert run.summary["verdict/H2"] == "confirmed" and run.summary["verdict/counts_against_the_need_for_software"] is False
    assert run.summary["no_signal/frozen/k"] == 0 and run.summary["verdict/check/loss_in_signals_found_worse_than_15_points"] is True
    rows = run.logged[0]["comparisons"].data
    assert {r[2] for r in rows} >= {"primary", "replication", "sensitivity", "estimate", "secondary", "cross-model"}
    assert len(run.logged[0]["arms"].data) == sum(len(a["groups"]) for m in res["models"].values() for a in m["arms"].values())
    sent = json.dumps([run.kw["config"], run.summary, rows, run.logged[0]["arms"].data], default=str)
    assert not re.search(r"\bc-[a-z]\d\d\b", sent) and not re.search(r"\bV\d+\b", sent)
