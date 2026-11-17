"""The combination-experiment analysis on synthetic run folders written by the tests. No real data.

    cd src/scorer && uv run --frozen pytest -q ../../scripts/test_factorial_analysis.py
"""

from __future__ import annotations

import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import factorial_analysis as fa  # noqa: E402
from analysis_common import Run, holm  # noqa: E402


# ---- builders --------------------------------------------------------------------------------------

def write_run(runs: Path, prefix: str, case: str, tier: int, *, valid: bool = True, false_claim: bool = False,
              planted: int = 0, found: int = 0, model: str = "provider/one-model") -> None:
    d = runs / f"{prefix}{case}"
    d.mkdir(parents=True)
    per = [{"variable": f"V{i + 1}", "planted": True, "claimed": i < found, "outcome": "detection" if i < found else "miss"}
           for i in range(planted)]
    per.append({"variable": "V9", "planted": False, "claimed": false_claim, "outcome": "false_claim" if false_claim else "correct_silence"})
    (d / "outcome.json").write_text(json.dumps({
        "case_id": case, "run_id": d.name, "tier": tier, "valid_claim": valid, "false_claims": int(false_claim) if valid else 0,
        "detections": found if valid else 0, "false_claims_after_holdout": 0, "per_candidate": per if valid else []}))
    (d / "run.json").write_text(json.dumps({"run_id": d.name, "case_id": case, "usage": {"cost_usd": 0.002}, "wall_seconds": 20.0,
                                            "model_id": model, "suite_build_id": "aaaaaaaaaaaaaaaa"}))


def full_design(letters: str) -> list[dict]:
    arms = []
    for signs in itertools.product((-1, 1), repeat=len(letters)):
        tag = "a" + "".join("1" if s > 0 else "0" for s in signs)
        arms.append({"tag": tag, "levels": dict(zip(letters, signs)), "prefix": f"r-t-harness-{tag}-"})
    return arms


def write_design(runs: Path, arms: list[dict], name: str = "t", **extra) -> Path:
    path = runs / "experiments" / name / "design.json"
    path.parent.mkdir(parents=True)
    letters = sorted(arms[0]["levels"])
    path.write_text(json.dumps({"name": name, "design_type": f"full 2^{len(letters)}",
                                "factors": {f: {"name": f"setting {f}", "minus": "off", "plus": "on"} for f in letters},
                                "arms": arms, **extra}))
    return path


def memory_arms(letters: str, cases: list[tuple[str, int, int]], outcome) -> tuple[list[dict], dict]:
    """Arms held in memory. cases: (case id, tier, planted signals); outcome(levels, case index) -> Run fields."""
    arms = []
    for a in full_design(letters):
        by_case = {}
        for i, (c, tier, planted) in enumerate(cases):
            o = outcome(a["levels"], i)
            by_case[c] = Run(run_id=a["tag"] + c, case_id=c, tier=tier, valid=o.get("valid", True),
                             false_claim=o.get("false_claim", False), false_claim_after_holdout=False, n_planted=planted,
                             n_found=o.get("found", 0), cost_usd=None, seconds=None)
        arms.append({**a, "by_case": by_case})
    return arms, fa.case_facts(arms)


CASES = [(f"c-n{i:02d}", 0, 0) for i in range(20)] + [(f"c-p{i:02d}", 2, 1) for i in range(10)] + [(f"c-d{i:02d}", 4, 1) for i in range(10)]


# ---- the estimates ---------------------------------------------------------------------------------

def test_a_planted_main_effect_is_recovered_with_the_right_sign(tmp_path):
    """Factor A at + cuts false claims from about 60% to about 10% and costs some detection. Seed 7."""
    rng = np.random.default_rng(7)
    arms = full_design("ABC")
    for a in arms:
        for case, tier, planted in CASES:
            p_false = 0.10 if a["levels"]["A"] > 0 else 0.60
            p_found = 0.70 if a["levels"]["A"] > 0 else 0.95
            write_run(tmp_path, a["prefix"], case, tier, false_claim=bool(rng.random() < p_false), planted=planted,
                      found=int(planted and rng.random() < p_found))
    design = fa.read_design(write_design(tmp_path, arms))
    res = fa.analyse(design, tmp_path, {"A": -1, "B": -1, "C": -1}, n_boot=300, seed=1)
    a_fc = res["factors"]["A"]["outcomes"]["false_claim_all"]
    assert a_fc["effect"] < -0.35 and a_fc["ci95_t"][1] < 0 and a_fc["ci95_bootstrap"][1] < 0 and a_fc["p"] < 0.001
    assert a_fc["n_cases"] == 40 and a_fc["n_cases_dropped"] == 0
    assert res["factors"]["A"]["outcomes"]["false_claim_no_signal"]["n_cases"] == 20
    assert res["factors"]["A"]["outcomes"]["false_claim_padding"]["n_cases"] == 10
    a_det = res["factors"]["A"]["outcomes"]["detection"]
    assert a_det["n_cases"] == 20 and a_det["effect"] < 0
    # the rule sees fewer false claims at + and chooses it, whatever detection says
    assert res["factors"]["A"]["decision"]["chosen"] == 1 and res["factors"]["A"]["decision"]["branch"] == 2
    assert res["chosen"]["A"] == 1 and res["n_arms"] == 8 and res["cases_per_tier"] == {"0": 20, "2": 10, "4": 10}
    # per-arm counts are by tier
    arm = res["arms"][0]
    assert arm["tiers"]["0"]["cases"] == 20 and arm["tiers"]["2"]["planted"] == 10 and arm["scored"] == 40


def test_a_factor_with_no_effect_is_covered_by_its_interval_in_most_experiments():
    """200 simulated experiments, seed 12345: 8 arms, 30 no-signal cases, a false claim with
    probability 0.3 whatever the settings. A 95% interval for factor B should hold zero in about 190
    of them; at least 180 is required."""
    rng = np.random.default_rng(12345)
    cases = [(f"c-{i:03d}", 0, 0) for i in range(30)]
    covered = 0
    for _ in range(200):
        draws = rng.random((8, 30)) < 0.3
        order = {a["tag"]: k for k, a in enumerate(full_design("ABC"))}
        arms, facts = memory_arms("ABC", cases, lambda levels, i: {})
        for a in arms:
            for i, (c, _, _) in enumerate(cases):
                r = a["by_case"][c]
                a["by_case"][c] = Run(r.run_id, r.case_id, r.tier, True, bool(draws[order[a["tag"]], i]), False, 0, 0, None, None)
        diffs, dropped, invalid, missing = fa.case_differences(arms, lambda a: a["levels"]["B"], "false_claim_all", [c for c, _, _ in cases])
        s = fa.summarise(diffs, n_boot=20, seed=1)
        assert not dropped and invalid == 0 and missing == 0
        covered += s["ci95_t"][0] <= 0 <= s["ci95_t"][1]
    assert covered >= 180, covered


def test_an_interaction_is_recovered_and_the_main_effects_stay_at_zero():
    # a false claim exactly when A and B are at the same level
    arms, facts = memory_arms("ABC", CASES, lambda levels, i: {"false_claim": levels["A"] * levels["B"] > 0})
    ab = fa.estimate(arms, lambda a: a["levels"]["A"] * a["levels"]["B"], facts, 100, 1)["false_claim_all"]
    assert ab["effect"] == 1.0 and ab["ci95_t"] == [1.0, 1.0]
    for f in "AB":
        assert fa.estimate(arms, lambda a, f=f: a["levels"][f], facts, 100, 1)["false_claim_all"]["effect"] == 0.0


def test_interactions_are_listed_with_their_aliases_and_marked_exploratory(tmp_path):
    arms = full_design("AB")
    for a in arms:
        for case, tier, planted in CASES[:6]:
            write_run(tmp_path, a["prefix"], case, tier, false_claim=a["levels"]["A"] * a["levels"]["B"] > 0)
    design = fa.read_design(write_design(tmp_path, arms, aliases={"A*B": "CD"}))
    res = fa.analyse(design, tmp_path, {"A": -1, "B": -1}, n_boot=50)
    (inter,) = res["interactions"]
    assert inter["factors"] == "AB" and inter["alias"] == "CD" and inter["exploratory"] is True
    assert inter["outcomes"]["false_claim_all"]["effect"] == 1.0


# ---- the decision rule -----------------------------------------------------------------------------

def _outcomes(fc_effect, fc_ci, det_effect, det_ci):
    return {"false_claim_all": {"effect": fc_effect, "ci95_t": fc_ci}, "detection": {"effect": det_effect, "ci95_t": det_ci}}


def test_the_decision_rule_takes_each_of_its_four_branches():
    # 1: + raises false claims by more than a point, interval excludes zero -> -
    d = fa.decide(_outcomes(0.05, [0.02, 0.08], 0.20, [0.10, 0.30]), baseline_level=1)
    assert (d["chosen"], d["branch"]) == (-1, 1) and "raises false claims" in d["reason"]
    # 2: the mirror -> +
    d = fa.decide(_outcomes(-0.05, [-0.08, -0.02], -0.20, [-0.30, -0.10]), baseline_level=-1)
    assert (d["chosen"], d["branch"]) == (1, 2)
    # 3: false claims do not decide; detection does. Two ways of not deciding: an effect under one
    # point whose interval excludes zero, and a larger effect whose interval holds zero.
    d = fa.decide(_outcomes(0.005, [0.001, 0.009], -0.10, [-0.15, -0.05]), baseline_level=1)
    assert (d["chosen"], d["branch"]) == (-1, 3) and "finds more planted signals" in d["reason"]
    d = fa.decide(_outcomes(0.03, [-0.01, 0.07], 0.10, [0.02, 0.18]), baseline_level=-1)
    assert (d["chosen"], d["branch"]) == (1, 3)
    # 4: nothing excludes zero -> the baseline level, whichever it is
    for base in (-1, 1):
        d = fa.decide(_outcomes(0.03, [-0.01, 0.07], 0.05, [-0.02, 0.12]), baseline_level=base)
        assert (d["chosen"], d["branch"]) == (base, 4) and "no difference found" in d["reason"]
    # the numbers behind the choice are kept
    assert d["numbers"]["false_claim_all_effect"] == 0.03 and d["numbers"]["threshold"] == 0.01
    # nothing estimated at all -> the baseline
    assert fa.decide(_outcomes(None, None, None, None), baseline_level=1)["branch"] == 4


def test_holm_is_applied_across_the_factors_for_each_outcome(tmp_path):
    assert holm({"A": 0.01, "B": 0.04, "C": 0.03, "D": None}) == {"A": pytest.approx(0.03), "B": pytest.approx(0.06), "C": pytest.approx(0.06), "D": None}
    arms = full_design("AB")
    rng = np.random.default_rng(3)
    for a in arms:
        for case, tier, planted in CASES:
            write_run(tmp_path, a["prefix"], case, tier, false_claim=bool(rng.random() < (0.5 if a["levels"]["A"] < 0 else 0.1)),
                      planted=planted, found=planted)
    res = fa.analyse(fa.read_design(write_design(tmp_path, arms)), tmp_path, {"A": -1, "B": -1}, n_boot=50)
    for f in "AB":
        o = res["factors"][f]["outcomes"]["false_claim_all"]
        assert o["p_holm"] >= o["p"]
    ps = sorted(res["factors"][f]["outcomes"]["false_claim_all"]["p"] for f in "AB")
    assert min(res["factors"][f]["outcomes"]["false_claim_all"]["p_holm"] for f in "AB") == pytest.approx(min(1.0, 2 * ps[0]), abs=1e-5)


# ---- invalid and missing runs ----------------------------------------------------------------------

def test_invalid_runs_are_left_out_and_a_case_with_no_valid_run_at_a_level_is_dropped(tmp_path):
    arms = full_design("AB")                       # a00 (A-,B-), a01 (A-,B+), a10 (A+,B-), a11 (A+,B+)
    by_tag = {a["tag"]: a for a in arms}
    # case one: both A- runs make a false claim; of the A+ runs one is clean and one is invalid
    write_run(tmp_path, by_tag["a00"]["prefix"], "c-one", 0, false_claim=True)
    write_run(tmp_path, by_tag["a01"]["prefix"], "c-one", 0, false_claim=True)
    write_run(tmp_path, by_tag["a10"]["prefix"], "c-one", 0, false_claim=False)
    write_run(tmp_path, by_tag["a11"]["prefix"], "c-one", 0, valid=False)
    # case two: both A+ runs are invalid, so the case says nothing about A; it still says something about B
    write_run(tmp_path, by_tag["a00"]["prefix"], "c-two", 0, false_claim=True)
    write_run(tmp_path, by_tag["a01"]["prefix"], "c-two", 0, false_claim=False)
    write_run(tmp_path, by_tag["a10"]["prefix"], "c-two", 0, valid=False)
    write_run(tmp_path, by_tag["a11"]["prefix"], "c-two", 0, valid=False)
    # case three: one arm never ran it
    for tag in ("a00", "a01", "a10"):
        write_run(tmp_path, by_tag[tag]["prefix"], "c-three", 0, false_claim=False)
    res = fa.analyse(fa.read_design(write_design(tmp_path, arms)), tmp_path, {"A": -1, "B": -1}, n_boot=50)
    a = res["factors"]["A"]["outcomes"]["false_claim_all"]
    # A: case one gives 0 - 1 = -1 (the invalid run is left out of the + mean); case two is dropped; case three gives 0
    assert a["n_cases"] == 2 and a["effect"] == -0.5
    assert a["n_cases_dropped"] == 1 and a["dropped_case_ids"] == ["c-two"]
    assert a["invalid_runs_left_out"] == 3 and a["runs_missing"] == 1
    b = res["factors"]["B"]["outcomes"]["false_claim_all"]
    # B: case one (1+0)/2 at -, 1 at + -> +0.5; case two 1 at -, 0 at + -> -1; case three 0
    assert b["n_cases"] == 3 and b["n_cases_dropped"] == 0 and b["effect"] == pytest.approx((0.5 - 1.0 + 0.0) / 3, abs=1e-4)
    assert [x["tiers"]["0"]["valid"] for x in res["arms"]] == [3, 3, 2, 0]


# ---- reading, outputs, logging ---------------------------------------------------------------------

def test_the_design_reader_accepts_signs_and_refuses_a_factor_held_at_one_level(tmp_path):
    p = tmp_path / "d.json"
    p.write_text(json.dumps({"design": "half fraction", "runs": [{"name": "x1", "prefix": "r-x1-", "levels": {"A": "+", "B": "-"}},
                                                                {"name": "x2", "prefix": "r-x2-", "levels": {"A": "-", "B": "+"}}],
                             "factors": [{"letter": "A", "name": "direction rule", "low": "stated", "high": "two-sided"}]}))
    d = fa.read_design(p)
    assert d["design_type"] == "half fraction" and d["arms"][0] == {"tag": "x1", "prefix": "r-x1-", "levels": {"A": 1, "B": -1}}
    assert d["factors"]["A"] == {"name": "direction rule", "minus": "stated", "plus": "two-sided"} and d["factors"]["B"]["name"] == "B"
    p.write_text(json.dumps({"arms": [{"tag": "x1", "prefix": "r-x1-", "levels": {"A": 1}}, {"tag": "x2", "prefix": "r-x2-", "levels": {"A": 1}}]}))
    with pytest.raises(SystemExit, match="one level"):
        fa.read_design(p)
    assert fa.parse_baseline("A=-, B=+", ["A", "B"]) == {"A": -1, "B": 1}
    with pytest.raises(SystemExit, match="no level for B"):
        fa.parse_baseline("A=-", ["A", "B"])


def test_the_design_file_of_the_runner_is_read_with_its_fixed_settings(tmp_path):
    # the shape scripts/factorial.py writes: levels as signs, run_id_prefix, labels under "levels",
    # the alias report nested, and a factor the experiment holds at one level in every arm
    arms = [{"arm": i, "tag": f"a{i}", "levels": {"A": a, "B": b, "C": "+"}, "settings": {}, "env": {}, "unset": [],
             "run_id_prefix": f"r-t-harness-a{i}-"} for i, (a, b) in enumerate(itertools.product("-+", repeat=2))]
    p = tmp_path / "design.json"
    p.write_text(json.dumps({
        "name": "screen", "design": "full factorial", "varied": ["A", "B"], "fixed": {"C": "+"}, "model": "provider/one-model",
        "aliases": {"defining_relation": ["I"], "resolution": None, "main_effects": {}, "two_factor_interactions": {"AB": ["CD", "EF"]}},
        "factors": {f: {"name": f"setting {f}", "about": "", "levels": {"-": "off", "+": "on"}, "environment": {}} for f in "ABC"},
        "arms": arms}))
    d = fa.read_design(p)
    assert d["design_type"] == "full factorial" and d["model"] == "provider/one-model" and sorted(d["factors"]) == ["A", "B"]
    assert d["factors"]["A"] == {"name": "setting A", "minus": "off", "plus": "on"} and d["aliases"] == {"AB": "CD = EF"}
    assert d["fixed"] == {"C": {"name": "setting C", "minus": "off", "plus": "on", "level": 1}}
    assert d["arms"][1] == {"tag": "a1", "prefix": "r-t-harness-a1-", "levels": {"A": -1, "B": 1}}
    for a in d["arms"]:
        for case, tier, planted in CASES[:4]:
            write_run(tmp_path, a["prefix"], case, tier, false_claim=a["levels"]["A"] < 0)
    res = fa.analyse(d, tmp_path, {"A": -1, "B": -1}, n_boot=20)
    assert sorted(res["factors"]) == ["A", "B"] and res["fixed_settings"]["C"]["level"] == 1
    assert res["factors"]["A"]["outcomes"]["false_claim_all"]["effect"] == -1.0
    assert "Held at one level in every arm: C (setting C) at on." in fa.markdown(res)


def test_the_arms_are_refused_when_their_run_folders_cannot_be_told_apart_or_mix_models(tmp_path):
    def experiment(name: str, arms: list[dict], **design) -> Path:
        runs = tmp_path / name
        for a in arms:
            for case, tier, planted in CASES[:3]:
                write_run(runs, a["prefix"], case, tier, model=a.get("model", "provider/one-model"))
        return write_design(runs, [{k: v for k, v in a.items() if k != "model"} for a in arms], **design)

    # a prefix without its dash also matches the folders of the arm whose tag starts the same way
    arms = full_design("A")
    arms[0]["prefix"] = arms[0]["prefix"].rstrip("-")
    with pytest.raises(SystemExit, match="must end with '-'"):
        fa.analyse(fa.read_design(experiment("dash", arms)), tmp_path / "dash", {"A": -1})
    # the same prefix for two arms
    arms = full_design("A")
    arms[1]["prefix"] = arms[0]["prefix"]
    for case, tier, planted in CASES[:3]:
        write_run(tmp_path / "twice", arms[0]["prefix"], case, tier)
    with pytest.raises(SystemExit, match="listed more than once"):
        fa.analyse(fa.read_design(write_design(tmp_path / "twice", arms)), tmp_path / "twice", {"A": -1})
    # a second run folder for the same case of the same suite is refused, and the message names the prefix and no case
    arms = full_design("A")
    path = experiment("again", arms)
    d = tmp_path / "again" / f"{arms[0]['prefix']}retry-c-n00"
    d.mkdir()
    for name in ("run.json", "outcome.json"):
        (d / name).write_text((tmp_path / "again" / f"{arms[0]['prefix']}c-n00" / name).read_text())
    with pytest.raises(SystemExit, match="more than one run folder") as e:
        fa.analyse(fa.read_design(path), tmp_path / "again", {"A": -1})
    assert arms[0]["prefix"] in str(e.value) and "c-n00" not in str(e.value)
    # one arm run with another model would be read as the effect of a setting
    arms = full_design("A")
    arms[1]["model"] = "provider/other-model"
    with pytest.raises(SystemExit, match="one model"):
        fa.analyse(fa.read_design(experiment("models", arms)), tmp_path / "models", {"A": -1})
    # every arm run with a model other than the one the design names
    with pytest.raises(SystemExit, match="the design names other-model"):
        fa.analyse(fa.read_design(experiment("named", full_design("A"), model="anthropic/other-model")), tmp_path / "named", {"A": -1})


@pytest.fixture
def small_experiment(tmp_path):
    arms = full_design("AB")
    for a in arms:
        for case, tier, planted in CASES[:4] + CASES[20:23] + CASES[30:33]:
            write_run(tmp_path, a["prefix"], case, tier, false_claim=a["levels"]["A"] < 0, planted=planted, found=planted)
    write_run(tmp_path, arms[0]["prefix"], "c-lost", 0, valid=False)        # only one arm has it, and invalid: dropped everywhere
    write_design(tmp_path, arms)
    return tmp_path


def test_the_public_output_holds_no_case_id_and_no_variable_name(small_experiment, capsys):
    out, public = small_experiment / "analysis.json", small_experiment / "public.json"
    code = fa.main(["--experiment", "t", "--runs-dir", str(small_experiment), "--baseline", "A=-,B=-", "--out", str(out),
                    "--public-out", str(public), "--bootstrap", "50"])
    assert code == 0
    private, text = out.read_text(), public.read_text()
    assert "c-lost" in private                                    # the team's file names the dropped case
    assert not re.search(r"c-[a-z0-9]{3,}", text) and not re.search(r"\bV\d+\b", text) and "dropped_case_ids" not in text
    pub = json.loads(text)
    assert pub["factors"]["A"]["outcomes"]["false_claim_all"]["effect"] == -1.0 and pub["chosen"] == {"A": 1, "B": -1}
    assert pub["factors"]["B"]["decision"]["reason"].startswith("no difference found")
    table = capsys.readouterr().out
    # the screen is run after the design is frozen: the first line of the output says what it is
    assert table.splitlines()[0] == "exploratory: this does not change the frozen design" == pub["status"]
    assert "| A: setting A | off | on |" in table and "Chosen levels: A=+, B=-" in table and "Decision rule, fixed before" in table
    assert not re.search(r"c-[a-z0-9]{3,}", table)


def test_an_arm_with_no_scored_run_stops_the_analysis(tmp_path):
    arms = full_design("A")
    write_run(tmp_path, arms[0]["prefix"], "c-one", 0)
    write_design(tmp_path, arms)
    with pytest.raises(SystemExit, match="no scored run for arm"):
        fa.main(["--experiment", "t", "--runs-dir", str(tmp_path), "--baseline", "A=-"])
    with pytest.raises(SystemExit, match="no design file"):
        fa.main(["--experiment", "missing", "--runs-dir", str(tmp_path), "--baseline", "A=-"])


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


def test_the_experiment_is_logged_as_one_wandb_run_with_nothing_from_a_case(small_experiment, monkeypatch):
    from scorer import tracking

    fake = _Wandb()
    monkeypatch.setattr(tracking, "_wandb", lambda: fake)
    monkeypatch.setattr(tracking, "SECRET_FILES", ())
    for k in ("WANDB_ENTITY", "WANDB_MODE", "WANDB_DIR", "WANDB_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("WANDB_PROJECT", "honest-alpha-test")
    monkeypatch.setenv("WANDB_DIR", str(small_experiment / "wandb"))
    assert fa.main(["--experiment", "t", "--runs-dir", str(small_experiment), "--baseline", "A=-,B=-", "--bootstrap", "50",
                    "--wandb-offline"]) == 0
    (run,) = fake.runs
    assert run.kw["mode"] == "offline" and run.kw["job_type"] == "factorial" and run.kw["name"] == "factorial-t" and run.finished
    assert run.summary["factor/A/false_claim_all/effect"] == -1.0 and run.summary["factor/A/chosen"] == 1
    assert run.kw["config"]["baseline.A"] == -1 and run.kw["config"]["chosen.A"] == 1
    sent = json.dumps([run.kw["config"], run.summary, run.logged[0]["main_effects"].data, run.logged[0]["arms"].data], default=str)
    assert not re.search(r"c-[a-z0-9]{3,}", sent) and not re.search(r"\bV\d+\b", sent)
    # a payload that names a variable is refused
    public = fa.public_view(fa.analyse(fa.read_design(small_experiment / "experiments" / "t" / "design.json"), small_experiment,
                                       {"A": -1, "B": -1}, n_boot=20))
    public["factors"]["A"]["name"] = "the effect of V3"
    with pytest.raises(tracking.UnsafePayload):
        tracking.log_factorial(public, [], tracking.load_settings(offline=True), None)
