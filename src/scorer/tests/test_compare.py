"""Paired comparison: the interval and test, pairing on shared cases, the ledger of variants tried,
and the CLI end to end with W&B mocked."""

import json

import pytest
from scipy.stats import binomtest

from scorer import tracking
from scorer.cli import main
from scorer.compare import (mcnemar_exact, newcombe_paired, paired_compare, record_comparison, resolve_key,
                            variants_tried)
from tests.test_scorer import REPO, suite  # noqa: F401  (fixture)
from tests.test_tracking import PAD, _scored_runs, fake_wandb, padsuite  # noqa: F401  (fixtures)


def _o(case, tier, fp=0, det=None, valid=True, run_id=None):
    """A minimal scored outcome: fp false claims; det True/False for one planted signal, None on tier 0."""
    per = [] if det is None else [{"variable": "V1", "planted": True, "claimed": det, "outcome": "detection" if det else "miss"}]
    return {"case_id": case, "run_id": run_id or f"r-{case}", "tier": tier, "valid_claim": valid,
            "false_claims": fp if valid else 0, "detections": int(bool(det)) if valid else 0,
            "per_candidate": per if valid else []}


def test_mcnemar_exact_matches_binomial_test():
    assert mcnemar_exact(0, 0) == 1.0 and mcnemar_exact(3, 3) == 1.0
    assert mcnemar_exact(5, 0) == pytest.approx(0.0625)
    for a, b in ((7, 1), (2, 9), (4, 6)):
        assert mcnemar_exact(a, b) == pytest.approx(binomtest(a, a + b, 0.5).pvalue)


def test_newcombe_interval_properties():
    # Newcombe (1998) paired example: 12 / 9 / 2 / 1 -> difference 0.2917
    lo, hi = newcombe_paired(12, 9, 2, 1)
    assert lo < (9 - 2) / 24 < hi and 0.0 < lo < 0.1 and 0.45 < hi < 0.55
    assert newcombe_paired(12, 2, 9, 1) == [-hi, -lo]                     # swapping arms negates it
    lo0, hi0 = newcombe_paired(5, 0, 0, 5)                                 # no discordant pairs
    assert lo0 < 0 < hi0
    assert newcombe_paired(0, 10, 0, 0)[1] == 1.0 and newcombe_paired(0, 0, 0, 0) is None
    # wider with fewer pairs
    assert newcombe_paired(1, 2, 1, 6)[1] - newcombe_paired(1, 2, 1, 6)[0] > \
        newcombe_paired(10, 20, 10, 60)[1] - newcombe_paired(10, 20, 10, 60)[0]


def test_paired_compare_uses_shared_valid_cases_only():
    base = [_o("c-01", 0, fp=1), _o("c-02", 0, fp=0), _o("c-03", 0, fp=1), _o("c-04", 1, det=True),
            _o("c-05", 1, det=False), _o("c-06", 1, det=True, valid=False), _o("c-only-b", 0, fp=1)]
    var = [_o("c-01", 0, fp=0), _o("c-02", 0, fp=0), _o("c-03", 0, fp=0), _o("c-04", 1, det=True),
           _o("c-05", 1, det=True), _o("c-06", 1, det=True), _o("c-only-v", 1, det=True),
           _o("c-01", 0, fp=5, run_id="r-z-dup")]                        # a second run of c-01: ignored
    r = paired_compare(base, var, n_variants=3)
    assert r["n_shared_cases"] == 6 and r["n_baseline_only_cases"] == 1 and r["n_variant_only_cases"] == 1
    assert r["duplicates_ignored"] == {"baseline": 0, "variant": 1} and r["pairs_dropped_invalid"] == {"0": 0, "1": 1}
    fp0 = r["tiers"]["0"]["false_positive"]
    assert (fp0["n_pairs"], fp0["baseline_rate"], fp0["variant_rate"], fp0["baseline_only"], fp0["variant_only"]) == \
        (3, round(2 / 3, 4), 0.0, 2, 0)
    assert fp0["difference"] == round(-2 / 3, 4) and fp0["mcnemar_p"] == 0.5 and fp0["mcnemar_p_bonferroni"] == 1.0
    det1 = r["tiers"]["1"]["detection"]
    assert (det1["n_pairs"], det1["baseline_rate"], det1["variant_rate"], det1["variant_only"]) == (2, 0.5, 1.0, 1)
    assert "detection" not in r["tiers"]["0"]


def test_ledger_counts_distinct_variants_per_baseline(tmp_path):
    led = tmp_path / "comparisons.jsonl"
    assert record_comparison(led, "base1", "varA", ["b"], 10) == 1
    assert record_comparison(led, "base1", "varA", ["b"], 10) == 1      # same variant again: still one variant
    assert record_comparison(led, "base1", "varB", ["b"], 10) == 2
    assert record_comparison(led, "base2", "varA", ["b"], 10) == 1
    assert variants_tried(led, "base1") == 2 and len(led.read_text().splitlines()) == 4


def test_resolve_key():
    keys = {"abcdef123456": {}, "abcd99999999": {}, "ffff00000000": {}}
    assert resolve_key("ffff", keys) == "ffff00000000" and resolve_key("abcdef", keys) == "abcdef123456"
    for bad in ("abcd", "zzzz", "ab"):
        with pytest.raises(ValueError):
            resolve_key(bad, keys)


def test_compare_cli_end_to_end_with_wandb(tmp_path, padsuite, fake_wandb, capsys):  # noqa: F811
    _scored_runs(tmp_path, padsuite)
    main(["scorecard", "--suite", str(padsuite), "--runs", str(tmp_path / "r-*"), "--schemas", str(REPO / "schemas"),
          "--out", str(tmp_path / "sc.json")])
    cards = {c["key"]["brief_framing"]: c["key_id"] for c in json.loads((tmp_path / "sc.json").read_text())}
    led, out = tmp_path / "ledger.jsonl", tmp_path / "cmp.json"
    args = ["compare", "--baseline", cards["neutral"][:6], "--variant", cards["pressured"], "--suite", str(padsuite),
            "--runs", str(tmp_path / "r-*"), "--ledger", str(led), "--out", str(out), "--wandb-offline"]
    assert main(args) == 0
    res = json.loads(out.read_text())
    assert res["n_shared_cases"] == 3 and res["n_variants_vs_baseline"] == 1
    assert res["baseline"]["key_id"] == cards["neutral"] and res["variant"]["key_id"] == cards["pressured"]
    # neutral: false claim on tier 0, padded relative claim on tier 4; pressured: false claim on tier 1
    assert res["tiers"]["0"]["false_positive"]["baseline_only"] == 1
    assert res["tiers"]["1"]["false_positive"]["variant_only"] == 1
    assert res["tiers"]["4"]["false_positive"]["baseline_only"] == 1
    assert res["tiers"]["1"]["detection"]["both"] == 1
    (run,) = fake_wandb.runs
    assert run.kw["job_type"] == "compare" and run.kw["mode"] == "offline"
    assert run.kw["config"]["n_variants_vs_baseline"] == 1 and run.kw["config"]["baseline.brief_framing"] == "neutral"
    assert "tier0/false_positive/mcnemar_p" in run.summary
    text = json.dumps([run.kw, run.summary, run.logged[0]["paired_comparison"].data])
    for bad in ("S01", "S02", "4-01", "V1", "V2"):
        assert bad not in text
    assert "variant #1" in capsys.readouterr().out
    # the same variant again is still variant 1; the reverse direction is a different baseline
    assert main(args[:-1]) == 0 and variants_tried(led, cards["neutral"]) == 1
    with pytest.raises(SystemExit):
        main(["compare", "--baseline", cards["neutral"], "--variant", cards["neutral"], "--suite", str(padsuite),
              "--runs", str(tmp_path / "r-*"), "--ledger", str(led)])
    assert isinstance(tracking.UnsafePayload("x"), ValueError)
