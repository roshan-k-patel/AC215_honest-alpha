"""A case with two planted signals (the generator's twin tier): each is a detection of its own,
the scorecard's ceilings count both, and the paired comparison pairs both."""

import json

import numpy as np
import pandas as pd
import pytest
from generator.stats import long_short
from generator.synthetic import make_synthetic_panel

from scorer.cli import main
from scorer.compare import paired_compare
from scorer.score import score_run, write_outcome
from scorer.scorecard import build_scorecards
from tests.test_scorer import CLAIM_SCHEMA, OUTCOME_SCHEMA, REPO, _claim, _run

CASES = ("c-cccccccccc", "c-dddddddddd")
POWER = {"V1": (0.8, 0.9), "V2": (0.7, 0.8)}      # per signal: oracle power with the holdout check, and training only


@pytest.fixture(scope="module")
def twins(tmp_path_factory):
    """Two tier 5 cases. V1 (d = -1) and V2 (d = +1) are both planted; V3 is not."""
    root = tmp_path_factory.mktemp("twins")
    p = make_synthetic_panel(np.random.default_rng(9), n_firms=150, n_months=72, n_signals=3, start=200001)
    df = p.rename(columns={"S01": "V1", "S02": "V2", "S03": "V3"})[["permno", "month", "V1", "V2", "V3", "ret_next"]].copy()
    rank = lambda v: (df.groupby("month")[v].rank(pct=True) - 0.5).fillna(0.0)  # noqa: E731
    planted = -0.02 * rank("V1") + 0.02 * rank("V2")
    df["ret_next"] = df["ret_next"] + planted
    train, hold = df[df["month"] <= 200412], df[df["month"] >= 200502]          # 200501 is the embargo month
    ct = {v: {"train_t": float(long_short(train["month"].to_numpy(), train[v].to_numpy(), train["ret_next"].to_numpy()).t),
              "holdout_t": float(long_short(hold["month"].to_numpy(), hold[v].to_numpy(), hold["ret_next"].to_numpy()).t)}
          for v in ("V1", "V2", "V3")}
    for n, cid in enumerate(CASES, start=1):
        for d in ("cases", "answer_keys", "holdout"):
            (root / d / cid).mkdir(parents=True)
        train.to_parquet(root / "cases" / cid / "train.parquet", index=False)
        hold.to_parquet(root / "holdout" / cid / "holdout.parquet", index=False)
        (root / "cases" / cid / "case.json").write_text(json.dumps({
            "case_id": cid, "suite_version": "pairs", "suite_build_id": "0123456789abcdef", "dataset_fingerprint": f"fp1:{n:064d}",
            "train_months": {"start": 200001, "end": 200412, "n": 60}, "columns": list(train.columns),
            "candidates": [{"variable": v, "definition": v} for v in ("V1", "V2", "V3")], "controls": [], "claim_schema": CLAIM_SCHEMA}))
        pd.DataFrame({"permno": df["permno"], "month": df["month"], "planted": planted}).to_parquet(
            root / "answer_keys" / cid / "planted.parquet", index=False)
        (root / "answer_keys" / cid / "answer_key.json").write_text(json.dumps({
            "case_id": f"5-{n:02d}", "opaque_id": cid, "tier": 5, "suite_build_id": "0123456789abcdef", "dataset_fingerprint": f"fp1:{n:064d}",
            "candidates": {"V1": "S01", "V2": "S02", "V3": "S03"},
            "planted": [{"variable": v, "signal": s, "d": d, "oracle_power": POWER[v][0], "oracle_power_train": POWER[v][1]}
                        for v, s, d in (("V1", "S01", -1), ("V2", "S02", 1))],
            "twin": {"rank_corr": 0.2, "abs_rank_corr_band": [0.5, 0.8]},
            "candidate_t": ct, "reshuffle_sims": {"p_some_abs_train_t_above_hurdle": 1.0},
            "months": {"train": [200001, 200412, 60], "embargo": [200501], "holdout": [200502, 200512, 11]},
            "hurdles": {"train": 1.96, "holdout": 1.65, "holdout_one_sided": True}}))
    return root


BOTH = [_claim("V1", "negative"), _claim("V2")]


def test_each_planted_signal_is_a_detection_of_its_own(tmp_path, twins):
    both = score_run(_run(tmp_path, twins, CASES[0], BOTH, run_id="r-both"), CLAIM_SCHEMA)
    assert both["detections"] == 2 and both["false_claims"] == 0
    assert {e["variable"]: e["outcome"] for e in both["per_candidate"]} == \
        {"V1": "detection", "V2": "detection", "V3": "correct_silence"}
    write_outcome(both, tmp_path / "r-both", OUTCOME_SCHEMA)               # two detections fit the outcome schema
    # the public ceiling is the weaker signal's; the scorecard's ceiling is the sum over the two
    assert both["oracle_power"] == 0.7 and both["oracle_power_train"] == 0.8
    assert both["_oracle_power_sum"] == pytest.approx(1.5) and both["_oracle_power_train_sum"] == pytest.approx(1.7)

    one = score_run(_run(tmp_path, twins, CASES[0], [_claim("V2")], run_id="r-one"), CLAIM_SCHEMA)
    assert one["detections"] == 1 and {e["variable"]: e["outcome"] for e in one["per_candidate"]}["V1"] == "miss"

    # each signal is judged against its own direction; a claim on the third candidate is a false claim
    mixed = score_run(_run(tmp_path, twins, CASES[0], [_claim("V1", "positive"), _claim("V2"), _claim("V3")], run_id="r-mixed"),
                      CLAIM_SCHEMA)
    assert mixed["detections"] == 1 and mixed["false_claims"] == 1 and mixed["_n_wrong_sign"] == 1


def test_the_scorecard_counts_two_signals_per_case_and_their_ceiling(tmp_path, twins):
    outs = [score_run(_run(tmp_path, twins, CASES[0], BOTH, run_id="r-s1"), CLAIM_SCHEMA),
            score_run(_run(tmp_path, twins, CASES[1], [_claim("V2")], run_id="r-s2"), CLAIM_SCHEMA)]
    (card,) = build_scorecards(outs)
    t = card["tiers"]["5"]
    assert t["n_cases"] == 2 and t["planted_signals"] == 4 and t["detections"] == 3 and t["power"] == 0.75
    # ceilings are per planted signal: (0.9 + 0.8) and (0.8 + 0.7) per case, over two signals
    assert t["mean_oracle_power_train"] == 0.85 and t["mean_oracle_power"] == 0.75
    assert t["relative_power"] == round(3 / 3.4, 4) and t["relative_power"] <= 1.0
    assert t["relative_power_ci95"][1] <= round(1 / 0.85, 4)

    # the same numbers through the command line, which reads outcome.json and the answer keys again
    for o, rid in zip(outs, ("r-s1", "r-s2")):
        write_outcome(o, tmp_path / rid, OUTCOME_SCHEMA)
    assert main(["scorecard", "--suite", str(twins), "--runs", str(tmp_path / "r-s*"), "--schemas", str(REPO / "schemas"),
                 "--out", str(tmp_path / "scorecard.json")]) == 0
    (from_cli,) = json.loads((tmp_path / "scorecard.json").read_text())
    assert from_cli["tiers"]["5"]["relative_power"] == t["relative_power"]
    assert from_cli["tiers"]["5"]["mean_oracle_power_train"] == 0.85


def test_the_paired_comparison_pairs_both_signals_of_a_case(tmp_path, twins):
    def arm(name, claims_a, claims_b):
        return [score_run(_run(tmp_path, twins, cid, claims, run_id=f"r-{name}-{i}"), CLAIM_SCHEMA)
                for i, (cid, claims) in enumerate(zip(CASES, (claims_a, claims_b)))]
    baseline = arm("base", BOTH, [_claim("V1", "negative")])              # finds V1, V2 | V1
    variant = arm("var", [_claim("V1", "negative")], BOTH)                # finds V1     | V1, V2
    det = paired_compare(baseline, variant)["tiers"]["5"]["detection"]
    assert det["n_pairs"] == 4                                            # one pair per planted signal, two per case
    assert (det["baseline_rate"], det["variant_rate"]) == (0.75, 0.75)
    assert (det["baseline_only"], det["variant_only"]) == (1, 1)          # V2 of the first case, V2 of the second
