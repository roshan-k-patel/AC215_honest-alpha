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


COMMIT = "1111111aaaaaaa"


def write_run(runs: Path, prefix: str, case: str, tier: int, *, valid: bool = True, false_claim: bool = False,
              after: bool | None = None, planted: int = 0, found: int = 0, cost: float = 0.07, seconds: float = 25.0,
              scored: bool = True, model: str | None = None, commit: str = COMMIT, replayed: bool = True) -> None:
    """One run folder. The suite build comes from the suite named in the prefix (r-<suite>-...).
    replayed=False leaves the holdout replay out, as the scorer does when the holdout is not mounted."""
    d = runs / f"{prefix}{case}"
    d.mkdir(parents=True)
    build = BUILDS[prefix.split("-")[1]]
    (d / "run.json").write_text(json.dumps({"run_id": d.name, "case_id": case, "usage": {"cost_usd": cost}, "wall_seconds": seconds,
                                            "model_id": model or BIG, "code_commit": commit, "suite_build_id": build}))
    if not scored:
        return
    per = [{"variable": f"V{i + 1}", "planted": True, "claimed": i < found, "outcome": "detection" if i < found else "miss"}
           for i in range(planted)]
    per.append({"variable": "V9", "planted": False, "claimed": false_claim, "outcome": "false_claim" if false_claim else "correct_silence"})
    after = false_claim if after is None else after
    (d / "outcome.json").write_text(json.dumps({
        "case_id": case, "run_id": d.name, "tier": tier, "valid_claim": valid, "suite_build_id": build,
        "false_claims": int(false_claim) if valid else 0, "detections": found if valid else 0,
        "false_claims_after_holdout": (int(after) if valid else 0) if replayed else None, "per_candidate": per if valid else []}))


# The cases of two suites: s1 has every tier group, s2 adds no-signal and padding cases.
S1 = [(f"c-n{i:02d}", 0, 0) for i in range(12)] + [(f"c-p{i:02d}", 1 + i % 3, 1) for i in range(10)] + [(f"c-d{i:02d}", 4, 1) for i in range(6)]
S2 = [(f"c-m{i:02d}", 0, 0) for i in range(8)] + [(f"c-e{i:02d}", 4, 1) for i in range(4)]
PADDING = [c for c, t, _ in S1 + S2 if t == 4]            # 10 cases
NO_SIGNAL = [c for c, t, _ in S1 + S2 if t == 0]          # 20 cases
PLANTED = [c for c, t, _ in S1 if t in (1, 2, 3)]         # 10 cases


def write_arm(runs: Path, tag: str, *, false_on=(), invalid=(), missed=(), after_on=(), only_tiers=None, cost=0.07, suites=("s1", "s2"),
              model: str | None = None, commit: str = COMMIT, replayed: bool = True):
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
                      after=(case in after_on) if after_on else None, planted=planted, found=0 if case in missed else planted, cost=cost,
                      model=model, commit=commit, replayed=replayed)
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
    assert v["software_numbers"] == {"disciplined_free_agent_events": 6, "frozen_events": 0, "disciplined_free_agent_rate": 0.6,
                                     "frozen_rate": 0.0, "gap": 0.6, "mcnemar_p": 0.03125, "n_pairs": 10}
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
    spec["models"][SMALL] = {"free_agent": write_arm(tmp_path, "sfree", false_on=NO_SIGNAL[:2] + PADDING[:6], cost=0.004, model=SMALL),
                             "frozen": write_arm(tmp_path, "sfrozen", false_on=PADDING[:1], cost=0.002, model=SMALL)}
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
    # the shape scripts/suite_validity.py writes: per suite, tier "0", each procedure with its count of cases.
    # "bonferroni_net_of" is another procedure and is never added in.
    def suite(k, n):
        cell = lambda k, n: {"cases_with_a_false_claim": {"k": k, "n": n, "rate": k / n, "ci95": [0.0, 0.3]}}      # noqa: E731
        return {"reference_procedures": {"0": {"bonferroni": cell(k, n), "bonferroni_net_of": cell(5, n)}, "4": {"bonferroni": cell(3, 6)}}}

    ref = tmp_path / "validity.json"
    ref.write_text(json.dumps({"s1": suite(1, 12), "s2": suite(0, 8)}))
    res, md = run_analysis(tmp_path, base_scenario(tmp_path), "--reference", str(ref))
    assert res["reference_bonferroni_rule_no_signal"] == {"false_claim_cases": 1, "cases": 20, "rate": 0.05, "source": "validity.json",
                                                          "scope": "summed over the suites of the report"}
    assert "the mechanical Bonferroni rule gives a false claim on 1 of 20 no-signal cases" in md
    assert "reference, mechanical Bonferroni rule on no-signal cases: 1 of 20" in capsys.readouterr().out
    # the pooled figure is used when the report has one, and it is never added to the suites; the sealed form is unwrapped
    ref.write_text(json.dumps({"report": {"s1": suite(1, 12), "s2": suite(0, 8), "_pooled": suite(2, 20)}, "per_case": {}}))
    assert ca.read_reference(ref) == {"false_claim_cases": 2, "cases": 20, "rate": 0.1, "source": "validity.json",
                                      "scope": "pooled over the suites of the report"}
    # the file of one suite
    ref.write_text(json.dumps(suite(1, 12)))
    assert (ca.read_reference(ref)["false_claim_cases"], ca.read_reference(ref)["cases"]) == (1, 12)
    # a file in another shape is skipped with a message, and the analysis still runs
    ref.write_text(json.dumps({"something": "else"}))
    res, _ = run_analysis(tmp_path / "again", base_scenario(tmp_path / "again"), "--reference", str(ref))
    assert "reference_bonferroni_rule_no_signal" not in res and "it is skipped" in capsys.readouterr().out


# ---- defects found in review: one test each -----------------------------------------------------------

PAD40 = [f"c-d{i:02d}" for i in range(40)]


def padding_arm(runs: Path, tag: str, false_on=(), cases=PAD40, **kw) -> list[str]:
    prefix = f"r-s1-arm-{tag}-"
    for c in cases:
        write_run(runs, prefix, c, 4, false_claim=c in false_on, planted=1, found=1, **kw)
    return [prefix]


def test_the_five_point_margin_is_decided_on_whole_counts(tmp_path):
    # 40 padding cases: 2 more false claims is exactly 5 points, which is within the margin at every
    # level of the frozen design (in floating point, 7/40 - 5/40 is above 0.05). 3 more is outside.
    for kf in (0, 1, 5, 7, 10):
        for extra, expected in ((2, True), (3, False)):
            d = tmp_path / f"k{kf}e{extra}"
            d.mkdir()
            spec = {"primary_model": BIG, "models": {BIG: {
                "free_agent": padding_arm(d, "free", PAD40[:30]), "frozen": padding_arm(d, "frozen", PAD40[:kf]),
                "free_agent_disciplined": padding_arm(d, "disc", PAD40[:kf + extra])}}}
            res, _ = run_analysis(d, spec)
            v = res["models"][BIG]["verdict"]
            assert v["software_numbers"]["mcnemar_p"] >= 0.05                       # 2 or 3 cases changed one way
            assert v["counts_against_the_need_for_software"] is expected, (kf, extra)
    assert all(ca.within_margin(k + 2, k, 40) and not ca.within_margin(k + 3, k, 40) for k in range(38))
    assert ca.within_margin(0, 9, 40) and ca.within_margin(1, 0, 20) and not ca.within_margin(2, 0, 39)


def test_the_fifteen_point_bound_is_decided_on_whole_counts_and_is_strict(tmp_path):
    # 20 planted cases in tiers 1 to 3. The frozen design misses 3: a loss of exactly 15 points, which
    # does not count. It misses 4: 20 points, which counts.
    planted = [(f"c-p{i:02d}", 1 + i % 3) for i in range(20)]
    for missed, expected in ((3, False), (4, True)):
        d = tmp_path / f"m{missed}"
        d.mkdir()
        for tag, miss in (("free", ()), ("frozen", [c for c, _ in planted[:missed]])):
            for c, tier in planted:
                write_run(d, f"r-s1-arm-{tag}-", c, tier, planted=1, found=0 if c in miss else 1)
            for c in PAD40[:10]:
                write_run(d, f"r-s1-arm-{tag}-", c, 4, false_claim=tag == "free", planted=1, found=1)
        res, _ = run_analysis(d, {"primary_model": BIG, "models": {BIG: {"free_agent": ["r-s1-arm-free-"], "frozen": ["r-s1-arm-frozen-"]}}})
        v = res["models"][BIG]["verdict"]
        assert v["numbers"]["signals_found_tiers_1_to_3"] == {"frozen": 20 - missed, "free_agent": 20, "pairs": 20}
        assert v["checks"]["loss_in_signals_found_worse_than_15_points"] is expected and v["counts_against_the_design"] is expected
    # 34 of 40 against 40 of 40 is exactly 15 points; in floating point 0.85 - 1.0 is below -0.15
    assert 34 / 40 - 40 / 40 < -0.15 and not ca.loss_beyond_bound(40, 34, 40) and ca.loss_beyond_bound(40, 33, 40)


def test_a_test_is_decided_on_the_exact_p_and_never_on_the_rounded_one():
    from analysis_common import exact_p
    c = {"variant_only": 0, "baseline_only": 6, "mcnemar_p": 0.05}          # a display value that was rounded up to the line
    assert exact_p(c) == pytest.approx(2 * 0.5 ** 6) and exact_p(c) < ca.ALPHA


def test_two_run_folders_for_one_case_in_a_replicate_stop_the_analysis(tmp_path):
    # five frozen runs stopped and were launched again under a second prefix, listed in the same replicate
    free = padding_arm(tmp_path, "free", PAD40[:30])
    frozen = padding_arm(tmp_path, "frozen")
    for c in PAD40[:5]:
        write_run(tmp_path, "r-s1-arm-frozenr-", c, 4, false_claim=True, planted=1, found=1)
    spec = {"primary_model": BIG, "models": {BIG: {"free_agent": free, "frozen": frozen + ["r-s1-arm-frozenr-"]}}}
    with pytest.raises(SystemExit) as e:
        run_analysis(tmp_path, spec)
    msg = str(e.value)
    assert "5 case(s) have more than one run folder" in msg and "r-s1-arm-frozen-" in msg and "r-s1-arm-frozenr-" in msg
    assert f"{BIG}, frozen, replicate 1" in msg and not re.search(r"c-d\d\d", msg)
    assert not (tmp_path / "out" / "results.json").exists()


def test_prefixes_must_end_with_a_dash_and_must_not_overlap_or_repeat(tmp_path):
    free = padding_arm(tmp_path, "free", PAD40[:30])
    padding_arm(tmp_path, "frozen", cases=PAD40[1:])
    padding_arm(tmp_path, "frozen2", PAD40[:1])

    def refused(arms: dict, pattern: str) -> str:
        with pytest.raises(SystemExit, match=pattern) as e:
            run_analysis(tmp_path, {"primary_model": BIG, "models": {BIG: arms}})
        assert not re.search(r"c-d\d\d", str(e.value))
        return str(e.value)

    # without its dash, the prefix of replicate 1 also matches the run folders of replicate 2
    refused({"free_agent": free, "frozen": {"replicates": [["r-s1-arm-frozen"], ["r-s1-arm-frozen2-"]]}}, "must end with '-'")
    # the same prefix as two replicates of one arm, and as a second arm
    refused({"free_agent": {"replicates": [free, free]}, "frozen": ["r-s1-arm-frozen-"]}, "listed more than once")
    refused({"free_agent": free, "frozen": free}, "listed more than once")
    # two prefixes, each with its dash, that match the same run folders
    msg = refused({"free_agent": free, "frozen": ["r-s1-arm-frozen-"], "counting_only": ["r-s1-arm-"]}, "matched by more than one prefix")
    assert "r-s1-arm-frozen-" in msg and "counting_only" in msg
    # a twin prefix that repeats a registered one is refused as well
    with pytest.raises(SystemExit, match="listed more than once"):
        run_analysis(tmp_path, {"primary_model": BIG, "models": {BIG: {"free_agent": free, "frozen": ["r-s1-arm-frozen-"]}},
                                "exploratory_twin": {BIG: {"frozen": ["r-s1-arm-frozen-"]}}})


def test_the_same_case_id_in_two_suites_is_two_cases(tmp_path):
    ten = PAD40[:10]
    arms = {}
    for arm, tag, false_claim in (("free_agent", "free", True), ("frozen", "frozen", False)):
        for suite in ("s1", "s2"):
            for c in ten:
                write_run(tmp_path, f"r-{suite}-arm-{tag}-", c, 4, false_claim=false_claim, planted=1, found=1)
        arms[arm] = [f"r-s1-arm-{tag}-", f"r-s2-arm-{tag}-"]
    res, _ = run_analysis(tmp_path, {"primary_model": BIG, "models": {BIG: arms}})
    m = res["models"][BIG]
    assert res["cases"]["padding"] == 20 and m["primary"]["H2"]["n_pairs"] == 20 and m["primary"]["H2"]["baseline_only"] == 20
    assert m["arms"]["frozen"]["valid"] == 20 and len(m["arms"]["frozen"]["suite_build_ids"]) == 2
    assert {s: x["frozen"]["padding"]["valid"] for s, x in m["by_suite"].items()} == {"s1": 10, "s2": 10}
    # the suite build is read from run.json when outcome.json does not carry it
    o = tmp_path / "r-s2-arm-frozen-c-d00" / "outcome.json"
    o.write_text(json.dumps({k: v for k, v in json.loads(o.read_text()).items() if k != "suite_build_id"}))
    res2, _ = run_analysis(tmp_path, {"primary_model": BIG, "models": {BIG: arms}})
    assert res2["models"][BIG]["primary"]["H2"]["n_pairs"] == 20


def test_a_missing_holdout_replay_is_never_read_as_no_false_claim_left(tmp_path, capsys):
    from analysis_common import load_run

    spec = base_scenario(tmp_path)
    spec["models"][BIG]["frozen"] = write_arm(tmp_path, "frozennr", missed=("c-p00", "c-p01"), replayed=False)
    assert load_run(tmp_path / "r-s1-arm-frozennr-c-n00").false_claim_after_holdout is None
    res, md = run_analysis(tmp_path, spec)
    m = res["models"][BIG]
    after = [c for c in m["secondary"] if c["outcome"] == "false_claim_after_holdout"]
    assert len(after) == 3 and all(c["not_computed"] and c["n_pairs"] == 0 and c["mcnemar_p"] is None and c["difference"] is None for c in after)
    assert "have no holdout replay" in after[0]["not_computed"]
    frozen_rate = m["arms"]["frozen"]["groups"]["padding"]["false_claim_after_holdout"]
    assert frozen_rate["k"] is None and frozen_rate["rate"] is None and "no holdout replay" in frozen_rate["not_computed"]
    assert m["arms"]["free_agent"]["groups"]["padding"]["false_claim_after_holdout"]["k"] == 3        # an arm with its replays is unchanged
    # the output says so, and every other comparison still runs
    assert md.count("| not computed: ") >= 3 and "not computed: after_holdout_padding" in capsys.readouterr().out
    assert m["primary"]["H2"]["verdict"] == "confirmed" and m["primary"]["H2"]["n_pairs"] == 10
    assert next(c for c in m["secondary"] if c["id"] == "conditional_check_padding")["n_pairs"] == 10


def test_a_run_made_with_another_model_stops_the_analysis(tmp_path):
    free = padding_arm(tmp_path, "free", PAD40[:30])
    spec = {"primary_model": BIG, "models": {BIG: {"free_agent": free, "frozen": padding_arm(tmp_path, "frozen", model=SMALL)}}}
    with pytest.raises(SystemExit) as e:
        run_analysis(tmp_path, spec)
    msg = str(e.value)
    assert f"{BIG}, frozen, replicate 1" in msg and SMALL in msg and f"names {BIG}" in msg and not re.search(r"c-d\d\d", msg)
    # one run of another model among the others is enough, scored or unscored
    spec["models"][BIG]["frozen"] = padding_arm(tmp_path, "frozenb")
    write_run(tmp_path, "r-s1-arm-frozenb-", "c-late", 4, model=SMALL, scored=False)
    with pytest.raises(SystemExit, match=SMALL):
        run_analysis(tmp_path, spec)
    # a provider name in front of the model id is the same model, on either side
    d = tmp_path / "p"
    d.mkdir()
    named = {"primary_model": "anthropic/claude-x", "models": {"anthropic/claude-x": {
        "free_agent": padding_arm(d, "free", PAD40[:30], model="claude-x"), "frozen": padding_arm(d, "frozen", model="anthropic/claude-x")}}}
    res, _ = run_analysis(d, named)
    assert res["models"]["anthropic/claude-x"]["primary"]["H2"]["verdict"] == "confirmed"
    bare = {"primary_model": "claude-x", "models": {"claude-x": named["models"]["anthropic/claude-x"]}}
    assert run_analysis(d, bare)[0]["models"]["claude-x"]["primary"]["H2"]["n_pairs"] == 40
    # the provider is all that may differ
    bare = {"primary_model": "openai/claude-x-mini", "models": {"openai/claude-x-mini": named["models"]["anthropic/claude-x"]}}
    with pytest.raises(SystemExit, match="claude-x-mini"):
        run_analysis(d, bare)


def test_the_runs_found_table_counts_suite_builds_and_code_commits_and_warns_on_two_commits(tmp_path, capsys):
    spec = base_scenario(tmp_path)
    res, md = run_analysis(tmp_path / "a", spec, "--runs-dir", str(tmp_path))
    a = res["models"][BIG]["arms"]["frozen"]
    assert len(a["suite_build_ids"]) == 2 and a["code_commits"] == [COMMIT] and res["warnings"] == []
    assert "| Suite builds | Code commits |" in md and re.search(r"\| Frozen design \| 1 \| 40 \| 40 \| 40 \| 0 \| 0 \| 2 \| 1 \|", md)
    out = capsys.readouterr().out
    assert re.search(r"frozen\s+found\s+40.*suite builds 2\s+code commits 1", out) and "WARNING" not in out and "Warning" not in md
    # one frozen run was made at another commit
    p = tmp_path / "r-s1-arm-frozen-c-n00" / "run.json"
    p.write_text(json.dumps({**json.loads(p.read_text()), "code_commit": "2222222bbbbbbb"}))
    res, md = run_analysis(tmp_path / "b", spec, "--runs-dir", str(tmp_path))
    assert len(res["models"][BIG]["arms"]["frozen"]["code_commits"]) == 2 and len(res["warnings"]) == 1
    assert "Warning: " in md and "its runs carry 2 code commits (1111111, 2222222)" in md
    assert "WARNING: " in capsys.readouterr().out
    assert res["models"][BIG]["primary"]["H2"]["verdict"] == "confirmed"                 # a warning, and the analysis still runs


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
    spec["models"][SMALL] = {"free_agent": write_arm(tmp_path, "sfree", false_on=PADDING[:6], model=SMALL),
                             "frozen": write_arm(tmp_path, "sfrozen", model=SMALL)}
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
