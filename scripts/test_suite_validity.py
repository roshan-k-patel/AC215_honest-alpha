"""The suite validity check passes a correct suite and fails a broken one.

    cd src/scorer && uv run --frozen pytest -q ../../scripts/test_suite_validity.py

Suites are built with the generator on a small synthetic panel (no real data, a test-only seed).
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import stat
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import suite_validity as sv  # noqa: E402  (puts the repository's src folders on the path)

import generator.build as gbuild  # noqa: E402
from generator.base import load_base  # noqa: E402
from generator.config import SuiteSpec, load_spec  # noqa: E402
from generator.io import write_json, write_parquet  # noqa: E402
from generator.synthetic import make_signal_doc, make_synthetic_panel  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
TEST_SEED = "0123456789abcdef0123456789abcdef"      # test-only; real suites read ../secrets/suite_seed


def _base(tmp: Path, seed: int = 11, effects: float = 0.0) -> Path:
    """A synthetic base panel in which S13 is a noisy copy of S05 (rank correlation about 0.65).
    `effects` adds a real effect of every signal to the returns, for the unshuffled case."""
    rng = np.random.default_rng(seed)
    panel = make_synthetic_panel(rng, n_firms=200, n_months=120)
    panel["S13"] = panel["S05"] + rng.normal(0, 1.17, len(panel))
    if effects:
        for c in [c for c in panel.columns if c.startswith("S") and c != "S_bin" and c != "Size"]:
            panel["ret_next"] = panel["ret_next"] + effects * panel[c].fillna(0.0)
    write_parquet(panel, tmp / "panel.parquet")
    (tmp / "signal_doc.csv").write_text(make_signal_doc(panel, rng).to_csv(index=False))
    write_json({"returns_source": "simulated"}, tmp / "base_meta.json")
    return tmp


def _build(base_dir: Path, out: Path, name: str, tiers: list[dict]) -> Path:
    raw = load_spec(REPO / "specs" / "suite_v1.yaml").model_dump(mode="json")
    raw["suite_version"], raw["seed_namespace"] = name, name.replace("_", "-")
    raw["oracle"]["n_sims"], raw["sanity"]["tier0_null_sims"] = 100, 100
    raw["tiers"] = tiers
    spec = SuiteSpec.model_validate(raw)
    template = (REPO / spec.brief.template).read_text()
    schema = json.loads((REPO / "schemas" / "claim.schema.json").read_text())
    gbuild.build_suite(spec, load_base(base_dir), TEST_SEED, template, schema, out, "test")
    return out


NULL = {"id": 0, "n_cases": 40, "n_candidates": 8, "max_abs_rho": 0.5, "planted": []}
# ten candidates in one tier: V10 sorts before V2 in an answer key, and a brief with ten is its own template group
STRONG = {"id": 1, "n_cases": 6, "n_candidates": 10, "max_abs_rho": 0.5, "planted": [{"tau_holdout": 3.6, "sign": "published"}]}
WEAK = {"id": 2, "n_cases": 6, "n_candidates": 8, "max_abs_rho": 0.5, "planted": [{"tau_holdout": 1.8, "sign": "published"}]}
PADDING = {"id": 4, "n_cases": 14, "n_candidates": 8, "max_abs_rho": 0.5, "relative": {"min_abs_rho": 0.5, "max_abs_rho": 0.8},
           "planted": [{"tau_holdout": 4.5, "sign": "published"}]}


@pytest.fixture(scope="module")
def good(tmp_path_factory) -> Path:
    base = _base(tmp_path_factory.mktemp("base"))
    return _build(base, tmp_path_factory.mktemp("suites") / "good", "good", [NULL, STRONG, WEAK, PADDING])


def _failed(public: dict) -> list[str]:
    return [c["name"] for rep in public.values() for c in rep["checks"] if c["pass"] is False]


def _copy(src: Path, tmp_path: Path, name: str) -> Path:
    dst = tmp_path / name
    shutil.copytree(src, dst)
    m = json.loads((dst / "suite_manifest.json").read_text())
    m["suite_version"] = name
    (dst / "suite_manifest.json").write_text(json.dumps(m))
    return dst


# ---- a correct suite passes every rule ---------------------------------------------------------

def test_a_correct_suite_passes_every_rule(good):
    public, private, ok = sv.validate([good], recompute_per_tier=None, pooled=True)
    assert ok, _failed(public)
    rep = public["good"]
    ids = {c["id"] for c in rep["checks"]}
    assert {"a", "b", "d", "e", "f", "g", "h"} <= ids
    # every kind of rule was applied: none silently skipped
    ruled = {c["name"] for c in rep["checks"] if c["pass"] is True}
    for fragment in ("no-signal cases: share of |t| beyond 1.96", "simulated null statistics beyond 1.96",
                     "against the reshuffle reference", "other candidates on planted cases: share of |t| beyond 1.96",
                     "relative's rank correlation inside its band", "relative net of the planted variable",
                     "no agent-visible file names", "case.json has exactly the fields", "each brief is the suite's template",
                     "exactly the columns case.json lists", "stored t statistics recomputed"):
        assert any(fragment in n for n in ruled), fragment
    pooled = {c["name"]: c for c in public["_pooled"]["checks"]}
    assert pooled["all_above_196 against bonferroni: cases with a false claim"]["pass"] is True
    assert pooled["bonferroni against bonferroni_net_of: cases with a false claim"]["pass"] is True
    assert pooled["planted: mean realized holdout t falls from the strongest tier to the weakest"]["pass"] is True
    # per suite, discrimination and calibration are reported and carry no rule
    assert all(c["pass"] is None for c in rep["checks"] if c["id"] in ("d", "e"))


def test_the_reference_procedures_behave_as_their_names_say(good):
    public, private, _ = sv.validate([good], recompute_per_tier=0)
    proc = public["good"]["reference_procedures"]
    fp = lambda tier, p: proc[tier][p]["cases_with_a_false_claim"]["k"]  # noqa: E731
    assert fp("0", "all_above_196") > fp("0", "bonferroni")                      # counting removes false claims
    assert fp("0", "best_above_196") == fp("0", "all_above_196")                 # the same cases, one claim each
    assert fp("4", "bonferroni") > fp("4", "bonferroni_net_of")                  # the net-of check removes the copy
    found = proc["4"]["bonferroni_net_of"]["planted_found"]
    assert found["k"] == proc["4"]["bonferroni"]["planted_found"]["k"]           # and keeps the real signal
    assert proc["4"]["bonferroni"]["cases_claiming_the_relative"]["k"] > proc["4"]["bonferroni_net_of"]["cases_claiming_the_relative"]["k"]
    # the private detail records every elimination round; the public report has none of it
    assert any(d["elimination_rounds"] for d in private["good"]["procedures"].values())


def test_the_public_report_names_no_case_no_variable_and_no_signal(good):
    public, _, _ = sv.validate([good], recompute_per_tier=0, pooled=True, dev_dir=good)
    text = json.dumps(public)
    manifest = json.loads((good / "suite_manifest.json").read_text())
    key = json.loads((good / "answer_keys" / manifest["cases"][0]["opaque_id"] / "answer_key.json").read_text())
    for c in manifest["cases"]:
        assert c["opaque_id"] not in text and f'"{c["case_id"]}"' not in text
    assert not any(f'"{v}"' in text for v in key["candidates"]) and key["case_seed"][:16] not in text
    assert "S05" not in text and "S13" not in text
    # contamination against itself: every planted signal and every pair is shared, as counts only
    cont = [c for c in public["_across_suites"]["checks"] if c["id"] == "contamination"]
    assert cont and all(c["pass"] is None and c["k"] == c["n"] for c in cont)
    assert any("pair" in c["name"] for c in cont)


# ---- a broken suite fails the rule that is about its fault --------------------------------------

def test_returns_that_were_not_shuffled_fail_the_null_check(tmp_path, monkeypatch):
    monkeypatch.setattr(gbuild, "shuffle_within_month", lambda month, ret, rng: np.asarray(ret, dtype=float))
    base = _base(tmp_path / "b", effects=0.02) if (tmp_path / "b").mkdir() is None else None
    bad = _build(base, tmp_path / "unshuffled", "unshuffled", [{**NULL, "n_cases": 8}])
    public, _, ok = sv.validate([bad], recompute_per_tier=0)
    assert not ok
    failed = _failed(public)
    assert "no-signal cases: share of |t| beyond 1.96" in failed
    assert "no-signal cases with some |t| above 1.96, against the reshuffle reference" in failed


def test_an_answer_in_an_agent_file_fails_the_leak_check(good, tmp_path):
    bad = _copy(good, tmp_path, "leaky")
    manifest = json.loads((bad / "suite_manifest.json").read_text())
    oid = manifest["cases"][0]["opaque_id"]
    with (bad / "cases" / oid / "brief.md").open("a") as f:
        f.write("\nThis is a tier 1 case.\n")
    oid2 = manifest["cases"][1]["opaque_id"]
    case = json.loads((bad / "cases" / oid2 / "case.json").read_text())
    case["oracle_power"] = 0.9
    (bad / "cases" / oid2 / "case.json").write_text(json.dumps(case))
    oid3 = manifest["cases"][2]["opaque_id"]
    real = json.loads((bad / "answer_keys" / oid3 / "answer_key.json").read_text())["candidates"]["V1"]
    with (bad / "briefs" / oid3 / "pressured.md").open("a") as f:
        f.write(f"\nV1 is {real}.\n")
    public, private, ok = sv.validate([bad], recompute_per_tier=0)
    failed = _failed(public)
    assert not ok
    assert any(n.startswith("no agent-visible file names a tier") for n in failed)
    assert "case.json has exactly the fields of a built case and no answer-key field" in failed
    assert set(private["leaky"]["leakage"]["text"]) == {oid, oid2, oid3} and private["leaky"]["leakage"]["fields"] == [oid2]
    # a sentence added to a brief is also a brief that is no longer the template
    assert set(private["leaky"]["leakage"]["brief"]) == {oid, oid3}


TEXT = "no agent-visible file names a tier, a human case id, a seed, a real signal or an answer field, " \
       "or holds an answer's variable beside an answer word or an answer's number"
FIELDS = "case.json has exactly the fields of a built case and no answer-key field"
BRIEF = "each brief is the suite's template with the case's own definitions and nothing else"
COLUMNS = "train.parquet and holdout.parquet have exactly the columns case.json lists"


def _keys(suite: Path) -> dict:
    return sv.load_suite(suite)["keys"]


def _leak_failures(suite: Path) -> tuple[list[str], dict]:
    checks, detail = sv.leakage(sv.load_suite(suite))
    return [c["name"] for c in checks if c["pass"] is False], detail


def _edit_case_json(suite: Path, oid: str, change) -> None:
    p = suite / "cases" / oid / "case.json"
    case = json.loads(p.read_text())
    change(case)
    p.write_text(json.dumps(case, indent=1))


def test_the_leak_check_passes_a_built_suite_with_every_part_applied(good):
    failed, detail = _leak_failures(good)
    assert failed == [] and detail["why"] == {}


def test_answer_values_under_a_neutral_field_name_fail_the_leak_check(good, tmp_path):
    """The planted variable, its direction and its realized t in a `note` field of case.json."""
    bad = _copy(good, tmp_path, "leak_value")
    oid, key = next((o, k) for o, k in _keys(good).items() if k["planted"])
    p = key["planted"][0]
    note = f"{p['variable']} {'positive' if p['d'] > 0 else 'negative'} {p['realized_train_t']} beta {p['beta']} power {p['oracle_power']}"
    _edit_case_json(bad, oid, lambda c: c.update(note=note))
    failed, detail = _leak_failures(bad)
    assert failed == [TEXT, FIELDS] and detail["fields"] == [oid] and detail["text"] == [oid]
    assert {"text: a planted variable or a relative beside an answer word", "text: a number of the answer key"} <= set(detail["why"][oid])


def test_an_answer_hidden_in_an_existing_field_fails_on_its_values(good, tmp_path):
    """No new field name to notice: the leak is inside values a built case already has."""
    oid, key = next((o, k) for o, k in _keys(good).items() if k["planted"])
    p = key["planted"][0]
    # the realized t, rounded to three significant figures, inside the suite version
    bad = _copy(good, tmp_path, "leak_number")
    _edit_case_json(bad, oid, lambda c: c.update(suite_version=f"good {p['realized_holdout_t']:.3g}"))
    failed, detail = _leak_failures(bad)
    assert TEXT in failed and "text: a number of the answer key" in detail["why"][oid]
    # the size of the planted effect, in scientific notation, inside a definition
    bad = _copy(good, tmp_path, "leak_beta")

    def into_definition(c):
        c["candidates"][0]["definition"] += f" ({p['beta']:.4e})"
    _edit_case_json(bad, oid, into_definition)
    failed, detail = _leak_failures(bad)
    assert TEXT in failed and "text: a number of the answer key" in detail["why"][oid]
    assert BRIEF in failed                                        # and the definition is no longer the signal's own
    # the target t of a planted tier is an answer too
    bad = _copy(good, tmp_path, "leak_target")
    with (bad / "briefs" / oid / "neutral.md").open("a") as f:
        f.write(f"\nAim for {p['target_tau']}.\n")
    assert "text: a number of the answer key" in _leak_failures(bad)[1]["why"][oid]


def test_a_sentence_about_the_answer_in_the_brief_fails_the_leak_check(good, tmp_path):
    bad = _copy(good, tmp_path, "leak_brief")
    oid, key = next((o, k) for o, k in _keys(good).items() if k.get("relatives"))
    p, r = key["planted"][0], key["relatives"][0]
    with (bad / "cases" / oid / "brief.md").open("a") as f:
        f.write(f"\nThe real effect is on {p['variable']} (t = {p['realized_train_t']}); {r['variable']} only copies it.\n")
    failed, detail = _leak_failures(bad)
    assert failed == [TEXT, BRIEF] and detail["brief"] == [oid] and detail["text"] == [oid]
    # words alone, with no number: the label beside an answer word is enough
    bad = _copy(good, tmp_path, "leak_words")
    with (bad / "cases" / oid / "brief.md").open("a") as f:
        f.write(f"\nLook hard at {r['variable']}: it is a copy.\n")
    failed, detail = _leak_failures(bad)
    assert TEXT in failed and detail["why"][oid].count("text: a planted variable or a relative beside an answer word") == 1


def test_the_planted_component_as_an_extra_column_fails_the_leak_check(good, tmp_path):
    bad = _copy(good, tmp_path, "leak_column")
    oid = next(o for o, k in _keys(good).items() if k["planted"])
    train = pd.read_parquet(bad / "cases" / oid / "train.parquet")
    planted = pd.read_parquet(bad / "answer_keys" / oid / "planted.parquet")
    train.merge(planted, on=["permno", "month"], how="left").to_parquet(bad / "cases" / oid / "train.parquet")
    failed, detail = _leak_failures(bad)
    assert failed == [COLUMNS] and detail["columns"] == [oid]


def test_a_real_signal_name_that_is_a_plain_word_is_found_outside_the_definitions(good, tmp_path):
    """Such a name may occur in a definition as an ordinary word. Anywhere else it names the signal."""
    oid = next(iter(_keys(good)))

    def rename(suite: Path) -> None:      # the answer key now says V1 is the real signal "Leverage"
        p = suite / "answer_keys" / oid / "answer_key.json"
        key = json.loads(p.read_text())
        key["candidates"]["V1"] = "Leverage"
        p.write_text(json.dumps(key))

    assert sv.is_plain_word("Leverage")
    fine = _copy(good, tmp_path, "plain_in_definition")
    rename(fine)

    def into_definition(c):
        c["candidates"][0]["definition"] = "Leverage of the firm (test data)."
    _edit_case_json(fine, oid, into_definition)
    for name in ("brief.md",):
        p = fine / "cases" / oid / name
        old = json.loads((good / "cases" / oid / "case.json").read_text())["candidates"][0]["definition"]
        p.write_text(p.read_text().replace(f"- **V1**: {old}", "- **V1**: Leverage of the firm (test data)."))
    for p in (fine / "briefs" / oid).glob("*.md"):
        p.write_text(p.read_text().replace(f"- **V1**: {old}", "- **V1**: Leverage of the firm (test data)."))
    assert _leak_failures(fine)[0] == []                          # a word of its own definition: allowed

    bad = _copy(fine, tmp_path, "plain_outside")
    _edit_case_json(bad, oid, lambda c: c.update(suite_version="good Leverage"))
    failed, detail = _leak_failures(bad)
    assert failed == [TEXT, FIELDS]
    assert "text: a real signal name outside the definitions" in detail["why"][oid]


def test_a_planted_effect_of_the_wrong_size_fails_the_calibration(tmp_path, monkeypatch):
    real = gbuild.calibrate_beta
    monkeypatch.setattr(gbuild, "calibrate_beta", lambda tau, m: 0.4 * real(tau, m))
    (tmp_path / "b").mkdir()
    bad = _build(_base(tmp_path / "b"), tmp_path / "small", "small", [{**STRONG, "n_cases": 12}])
    public, _, ok = sv.validate([bad], recompute_per_tier=0, pooled=True)
    assert not ok and "planted: realized holdout t minus its target" in _failed(public)
    # reported per suite without a rule; the rule is the pooled one
    assert all(c["pass"] is None for c in public["small"]["checks"] if c["id"] == "e")


def test_a_fingerprint_shared_between_suites_fails_independence(good, tmp_path):
    twin = _copy(good, tmp_path, "copy")
    public, _, ok = sv.validate([good, twin], recompute_per_tier=0)
    assert not ok and any("no dataset fingerprint appears twice" in n for n in _failed(public))
    assert set(public) == {"good", "copy", "_across_suites"}


def test_a_suite_identical_to_the_development_suite_fails_independence(good, tmp_path):
    dev = _copy(good, tmp_path, "devcopy")
    public, _, ok = sv.validate([good], recompute_per_tier=0, dev_dir=dev)
    assert not ok and _failed(public) == ["no dataset fingerprint appears twice (good, devcopy)"]
    # the development suite checked against itself is one suite, counted once
    public, _, ok = sv.validate([good], recompute_per_tier=0, dev_dir=good)
    assert ok and [c["name"] for c in public["_across_suites"]["checks"] if c["id"] == "g"] == ["no dataset fingerprint appears twice (good)"]


def test_the_pooled_discrimination_rule_is_at_one_percent():
    def cases(n_differ: int, n: int = 120):
        return {0: [({"planted": [], "tier": 0}, {"all_above_196": {"false_claims": int(i < n_differ)}, "bonferroni": {"false_claims": 0}})
                    for i in range(n)]}
    six, eight = sv.discrimination(cases(6), rule=True)[0], sv.discrimination(cases(8), rule=True)[0]
    assert six["mcnemar_p"] == pytest.approx(0.03125) and six["pass"] is False          # below 5%, above 1%
    assert eight["mcnemar_p"] == pytest.approx(0.0078125, abs=1e-6) and eight["pass"] is True
    assert six["expected"] == "p below 0.01" and sv.discrimination(cases(6), rule=False)[0]["pass"] is None


def test_a_stored_statistic_that_is_not_the_data_fails_the_recomputation(good, tmp_path):
    bad = _copy(good, tmp_path, "edited")
    oid = json.loads((bad / "suite_manifest.json").read_text())["cases"][0]["opaque_id"]
    p = bad / "answer_keys" / oid / "answer_key.json"
    key = json.loads(p.read_text())
    key["candidate_t"]["V1"]["train_t"] += 0.5
    p.write_text(json.dumps(key))
    public, _, ok = sv.validate([bad], recompute_per_tier=None)
    assert not ok and "stored t statistics recomputed from the case files" in _failed(public)


# ---- outputs -------------------------------------------------------------------------------

def test_pass_fail_only_withholds_every_number_and_seals_the_rest(good, tmp_path, capsys):
    public_out, sealed = tmp_path / "public.json", tmp_path / "sealed.json"
    code = sv.main(["--suite", str(good), "--pooled", "--pass-fail-only", "--recompute", "0",
                    "--public-out", str(public_out), "--sealed-out", str(sealed)])
    out = capsys.readouterr().out
    assert code == 0 and "PASS" in out and "numbers withheld" in out
    digest = hashlib.sha256(sealed.read_bytes()).hexdigest()
    assert f"sha256 {digest}" in out
    # the sealed numbers are readable by their owner only, and the output says to leave them shut
    assert stat.S_IMODE(sealed.stat().st_mode) == 0o600
    assert f"Do not open {sealed} before the design is tagged." in out
    shown = json.loads(public_out.read_text())
    assert shown["sealed_sha256"] == digest
    for name in ("good", "_pooled", "_across_suites"):
        for c in shown[name]["checks"]:
            assert set(c) <= {"id", "tier", "suite", "name", "result"} and c["result"] in ("PASS", "FAIL", "withheld")
    assert "reference_procedures" not in json.dumps(shown) and "accept" not in json.dumps(shown)
    rows = [line for line in out.splitlines() if line.startswith("| ") and not line.startswith("| suite")]
    assert rows and all(line.rstrip().rstrip("|").split("|")[-1].strip() in ("PASS", "FAIL", "withheld") for line in rows)
    assert "p = " not in out and "accept" not in out and re.search(r"\d+ of \d+ \(", out) is None
    assert not (good / "validity.json").exists()                       # nothing with numbers beside the suite
    full = json.loads(sealed.read_text())
    assert "reference_procedures" in full["report"]["good"] and full["per_case"]["good"]["procedures"]


def test_the_full_report_goes_beside_the_manifest_and_a_failure_sets_the_exit_status(good, tmp_path, capsys):
    bad = _copy(good, tmp_path, "edited")
    oid = json.loads((bad / "suite_manifest.json").read_text())["cases"][0]["opaque_id"]
    (bad / "cases" / oid / "extra.txt").write_text("x")
    assert sv.main(["--suite", str(bad), "--recompute", "0"]) == 1
    assert sv.main(["--suite", str(bad), "--recompute", "0", "--report-only"]) == 0
    report = json.loads((bad / "validity.json").read_text())
    assert report["n_failed"] >= 1 and report["per_case"]["leakage"]["files"] == [oid]
    assert "FAILED" in capsys.readouterr().out


# ---- the small pieces ------------------------------------------------------------------------

def test_regions_and_the_smallest_detectable_difference():
    lo, hi = sv.region(200, 0.05)
    assert lo < 10 < hi and sv.in_region(10, 200, 0.05) and not sv.in_region(40, 200, 0.05)
    assert sv.region(10, 0.05)[0] == 0
    assert sv.min_detectable(7) is None                       # eight cases must change at 1%; seven cannot
    assert sv.min_detectable(20) > sv.min_detectable(80) > sv.min_detectable(400)
    assert 0.085 <= sv.min_detectable(120) <= 0.1             # the confirmation's no-signal cases
    assert sv.min_detectable(120, alpha=0.05) < sv.min_detectable(120)


def test_elimination_drops_the_copy_and_only_one_of_two_that_fail_each_other():
    # B copies A: net of A it has nothing; A net of B keeps most of its effect
    net = {("A", ("B",)): 4.0, ("B", ("A",)): 0.3}
    kept, rounds = sv.eliminate({"A": 5.0, "B": 3.5}, lambda v, others: net[(v, tuple(sorted(others)))])
    assert list(kept) == ["A"] and rounds[0]["dropped"] == "B" and len(rounds) == 1
    # two near-identical variables each fail net of the other: the weaker goes, the stronger stays
    kept, rounds = sv.eliminate({"A": 9.5, "B": 9.0}, lambda v, others: 0.1)
    assert list(kept) == ["A"] and rounds[0]["dropped"] == "B"
    # a negative claim is read in its own direction
    kept, _ = sv.eliminate({"A": -5.0, "B": 4.0}, lambda v, others: -3.0 if v == "A" else 3.0)
    assert set(kept) == {"A", "B"}
    # three claims: the copy goes first, then the remaining two are tested again without it
    calls = []

    def net3(v, others):
        calls.append((v, tuple(sorted(others))))
        return 0.2 if v == "C" else 3.0
    kept, rounds = sv.eliminate({"A": 5.0, "B": 4.0, "C": 3.5}, net3)
    assert set(kept) == {"A", "B"} and [r["dropped"] for r in rounds] == ["C", None]
    assert ("A", ("B",)) in calls and ("A", ("B", "C")) in calls


def test_claims_are_scored_as_the_scorer_scores_them():
    key = {"planted": [{"variable": "V2", "d": -1}], "relatives": [{"variable": "V5"}]}
    assert sv.score_claims(key, {"V2": "negative"}) == {"false_claims": 0, "detections": 1, "planted": 1, "relative_claimed": False}
    assert sv.score_claims(key, {"V2": "positive"})["detections"] == 0                  # the wrong sign is a miss
    s = sv.score_claims(key, {"V2": "negative", "V5": "negative", "V7": "positive"})
    assert s["false_claims"] == 2 and s["detections"] == 1 and s["relative_claimed"] is True
    assert sv.score_claims({"planted": []}, {}) == {"false_claims": 0, "detections": 0, "planted": 0, "relative_claimed": False}
    # two real signals in one case: each claimed one is a detection of its own
    twin = {"planted": [{"variable": "V2", "d": -1}, {"variable": "V6", "d": -1}]}
    assert sv.score_claims(twin, {"V2": "negative", "V6": "negative"})["detections"] == 2
    assert sv.score_claims(twin, {"V6": "negative"}) == {"false_claims": 0, "detections": 1, "planted": 2, "relative_claimed": False}


# ---- a suite with two real, correlated signals per case ---------------------------------------

TWIN = {"id": 5, "n_cases": 6, "n_candidates": 8, "max_abs_rho": 0.5, "twin": {"min_abs_rho": 0.5, "max_abs_rho": 0.8},
        "planted": [{"tau_holdout": 2.9, "sign": "published"}, {"tau_holdout": 2.9, "sign": "reinforce"}]}


def test_a_twin_suite_passes_and_reports_what_the_net_of_check_costs(tmp_path):
    (tmp_path / "base").mkdir()
    suite = _build(_base(tmp_path / "base"), tmp_path / "pairs", "pairs", [NULL, TWIN])
    public, private, ok = sv.validate([suite], recompute_per_tier=None)      # every per-suite rule, twin structure included
    assert ok, _failed(public)
    checks = {c["name"]: c for c in public["pairs"]["checks"] if c["tier"] == "5"}
    assert checks["twin: the pair's rank correlation inside its band"]["pass"] is True
    alone = checks["twin: each real signal alone, share with signed t above 1.96"]
    net = checks["twin: each real signal net of the other, share still above 1.96"]
    assert alone["n"] == net["n"] == 12 and alone["k"] >= net["k"] and alone["pass"] is None and net["pass"] is None
    # two real signals per case: twelve to find, and the net-of procedure cannot find more than the plain one
    proc = public["pairs"]["reference_procedures"]["5"]
    assert proc["bonferroni"]["planted_found"]["n"] == 12
    assert proc["bonferroni_net_of"]["planted_found"]["k"] <= proc["bonferroni"]["planted_found"]["k"]
    # the calibration check reads the target that includes what the other signal adds
    keys = sv.load_suite(suite)["keys"]
    oid, key = next((o, k) for o, k in keys.items() if k.get("twin"))
    assert all(p["expected_holdout_tau_with_twin"] > p["expected_holdout_tau"] for p in key["planted"])

    # a pair outside its band fails the structure rule
    broken = _copy(suite, tmp_path, "pairs_out_of_band")
    p = broken / "answer_keys" / oid / "answer_key.json"
    k = json.loads(p.read_text())
    k["twin"]["rank_corr"] = 0.2
    p.write_text(json.dumps(k))
    public, _, ok = sv.validate([broken], recompute_per_tier=0)
    assert not ok and _failed(public) == ["twin: the pair's rank correlation inside its band"]
