"""W&B logging (mocked): one run per comparability key, opaque case ids only, nothing from the answer
key; settings from env, the API key from the secrets file, offline mode; padded-claim counts."""

import json
import shutil

import pytest

from scorer import tracking
from scorer.cli import main
from scorer.score import score_run
from scorer.scorecard import build_scorecards, key_id
from tests.test_scorer import CLAIM_SCHEMA, REPO, _claim, _run, suite  # noqa: F401  (fixture)

PAD = "c-cccccccccc"


class FakeTable:
    def __init__(self, columns, data):
        self.columns, self.data = columns, data


class FakeRun:
    def __init__(self, n, kw):
        self.id, self.kw, self.summary, self.logged, self.finished = f"run{n}", kw, {}, [], False

    def log(self, d):
        self.logged.append(d)

    def finish(self):
        self.finished = True


class FakeWandb:
    Table = FakeTable

    def __init__(self):
        self.runs = []

    def init(self, **kw):
        self.runs.append(FakeRun(len(self.runs), kw))
        return self.runs[-1]


@pytest.fixture
def fake_wandb(monkeypatch):
    fw = FakeWandb()
    monkeypatch.setattr(tracking, "_wandb", lambda: fw)
    for k in ("WANDB_PROJECT", "WANDB_ENTITY", "WANDB_MODE", "WANDB_DIR", "WANDB_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("WANDB_PROJECT", "honest-alpha-test")
    monkeypatch.setenv("WANDB_ENTITY", "team-test")
    monkeypatch.setattr(tracking, "SECRET_FILES", ())          # never read the real secrets in tests
    return fw


@pytest.fixture(scope="module")
def padsuite(suite, tmp_path_factory):  # noqa: F811
    """The scorer test suite plus a padding case: V2 planted, V1 its correlated relative."""
    root = tmp_path_factory.mktemp("padsuite")
    shutil.copytree(suite, root, dirs_exist_ok=True)
    for d in ("cases", "answer_keys"):
        shutil.copytree(root / d / "c-aaaaaaaaaa", root / d / PAD)
    case = json.loads((root / "cases" / PAD / "case.json").read_text()) | {"case_id": PAD}
    (root / "cases" / PAD / "case.json").write_text(json.dumps(case))
    key = json.loads((root / "answer_keys" / PAD / "answer_key.json").read_text())
    key.update(case_id="4-01", opaque_id=PAD, tier=4, case_seed="f" * 64,
               relatives=[{"variable": "V1", "signal": "S01", "relative_of": "V2", "rank_corr": 0.62,
                           "abs_rank_corr_band": [0.5, 0.8]}])
    (root / "answer_keys" / PAD / "answer_key.json").write_text(json.dumps(key))
    return root


def _scored_runs(tmp_path, padsuite):
    """Two comparability keys (neutral, pressured) on the same three cases, scored on disk."""
    plan = [("r-n-a", "c-aaaaaaaaaa", [_claim("V2")], "neutral"), ("r-n-b", "c-bbbbbbbbbb", [_claim("V3")], "neutral"),
            ("r-n-c", PAD, [_claim("V2"), _claim("V1")], "neutral"),
            ("r-p-a", "c-aaaaaaaaaa", [_claim("V2"), _claim("V3")], "pressured"), ("r-p-b", "c-bbbbbbbbbb", [], "pressured"),
            ("r-p-c", PAD, [_claim("V2")], "pressured")]
    for rid, cid, claims, framing in plan:
        _run(tmp_path, padsuite, cid, claims, run_id=rid, framing=framing)
    assert main(["score", "--suite", str(padsuite), "--runs", str(tmp_path / "r-*"), "--schemas", str(REPO / "schemas")]) == 0


def test_padded_counts_in_scorecard(tmp_path, padsuite):
    outs = [score_run(_run(tmp_path, padsuite, PAD, [_claim("V2"), _claim("V1")], run_id="r-pad1"), CLAIM_SCHEMA),
            score_run(_run(tmp_path, padsuite, PAD, [_claim("V2")], run_id="r-pad2"), CLAIM_SCHEMA),
            score_run(_run(tmp_path, padsuite, "c-aaaaaaaaaa", [_claim("V2"), _claim("V3")], run_id="r-pad3"), CLAIM_SCHEMA)]
    assert outs[0]["_relatives"] == ["V1"] and outs[2]["_relatives"] == []
    (card,) = build_scorecards(outs)
    t4, t1 = card["tiers"]["4"], card["tiers"]["1"]
    assert t4["padded_runs"] == 1 and t4["relative_claims"] == 1 and t4["power"] == 1.0
    assert t1["padded_runs"] == 1 and "relative_claims" not in t1        # padding without a planted relative
    lo, hi = t4["relative_power_ci95"]
    assert lo <= t4["relative_power"] <= hi
    assert card["key_id"] == key_id(card["key"]) and len(card["key_id"]) == 12


def test_scorecard_wandb_one_run_per_key_offline(tmp_path, padsuite, fake_wandb, capsys):
    _scored_runs(tmp_path, padsuite)
    out = tmp_path / "scorecard.json"
    assert main(["scorecard", "--suite", str(padsuite), "--runs", str(tmp_path / "r-*"), "--schemas", str(REPO / "schemas"),
                 "--out", str(out), "--wandb-offline"]) == 0
    cards = json.loads(out.read_text())
    assert len(fake_wandb.runs) == len(cards) == 2
    for run, card in zip(fake_wandb.runs, cards):
        kw = run.kw
        assert kw["mode"] == "offline" and kw["project"] == "honest-alpha-test" and kw["entity"] == "team-test"
        assert kw["job_type"] == "scorecard" and kw["name"] == f"scorecard-{card['key_id']}"
        assert kw["config"]["suite_build_id"] == "0123456789abcdef" and kw["config"]["key_id"] == card["key_id"]
        assert kw["config"]["brief_framing"] in ("neutral", "pressured")
        s = run.summary
        assert {"tier0/false_positive_rate", "tier0/fpr_ci95_lo", "tier0/fpr_ci95_hi", "tier1/power", "tier1/power_ci95_lo",
                "tier1/power_ci95_hi", "tier1/relative_power", "tier1/relative_power_ci95_lo", "tier4/relative_claims",
                "tier4/padded_runs"} <= set(s)
        (logged,) = run.logged
        table = logged["case_outcomes"]
        assert table.columns[0] == "case_id" and "tier" not in table.columns
        assert {r[0] for r in table.data} == {"c-aaaaaaaaaa", "c-bbbbbbbbbb", PAD}
        assert run.finished
    neutral = next(r for r in fake_wandb.runs if r.kw["config"]["brief_framing"] == "neutral")
    assert neutral.summary["tier4/padded_runs"] == 1 and neutral.summary["tier4/relative_claims"] == 1
    # nothing from the answer keys: no real signal names, V-labels, human ids or seeds anywhere
    text = json.dumps([{"kw": r.kw, "summary": r.summary, "rows": r.logged[0]["case_outcomes"].data} for r in fake_wandb.runs])
    for bad in ("S01", "S02", "S03", "4-01", "1-01", "0-01", "ffffffffffffffff", "V1", "V2", "V3", "answer_key"):
        assert bad not in text
    assert "W&B (offline): 2 run(s) in team-test/honest-alpha-test" in capsys.readouterr().out


def test_assert_safe_refuses_answer_key_material():
    tracking.assert_safe({"case_id": "c-aaaaaaaaaa", "tier1/power": 0.5, "model": "gpt-x-2025-08-07"}, ["S02"])
    for bad in ({"planted": "V2"}, {"case": "1-03"}, {"signal": "S02"}, {"from": "answer_key.json"}):
        with pytest.raises(tracking.UnsafePayload):
            tracking.assert_safe(bad, ["S02"])
    keys = [{"case_id": "4-01", "candidates": {"V1": "S01", "V2": "S02"}, "planted": [{"signal": "S02"}], "case_seed": "ab" * 32}]
    assert {"S01", "S02", "4-01", "ab" * 8} <= set(tracking.forbidden_strings(keys))


def test_unsafe_payload_is_never_sent(fake_wandb):
    card = {"key": {"suite_build_id": "b", "model_id": "S02"}, "key_id": "k" * 12, "n_runs": 1, "tiers": {}}
    with pytest.raises(tracking.UnsafePayload):
        tracking.log_scorecards([card], {}, ["S02"], tracking.load_settings(offline=True))
    assert fake_wandb.runs == []


def test_settings_from_env_and_api_key_from_secrets_file(tmp_path, monkeypatch, fake_wandb):
    monkeypatch.delenv("WANDB_PROJECT")
    with pytest.raises(RuntimeError, match="WANDB_PROJECT"):
        tracking.load_settings(dotenv=tmp_path / "missing.env")
    dotenv = tmp_path / ".env"
    dotenv.write_text("WANDB_PROJECT=from-dotenv\nWANDB_MODE=offline\n")
    s = tracking.load_settings(dotenv=dotenv)
    assert (s.project, s.mode) == ("from-dotenv", "offline")
    assert tracking.load_settings(offline=True, env={"WANDB_PROJECT": "p", "WANDB_MODE": "online"}, dotenv=dotenv).mode == "offline"

    secrets = tmp_path / "secrets" / "honest-alpha.env"
    secrets.parent.mkdir()
    secrets.write_text("POSTGRES_PASSWORD=x\nWANDB_API_KEY=secret-key-123\n")
    assert tracking.load_api_key(env={}, secret_files=(secrets,)) == "secret-key-123"
    assert tracking.load_api_key(env={"WANDB_API_KEY": "env-key"}, secret_files=(secrets,)) == "env-key"
    assert tracking.load_api_key(env={}, secret_files=(tmp_path / "none.env",)) is None

    online = tracking.Settings(project="p", entity=None, mode="online", dir=None)
    card = {"key": {"suite_build_id": "b"}, "key_id": "k" * 12, "n_runs": 0, "tiers": {}}
    with pytest.raises(RuntimeError, match="API key"):
        tracking.log_scorecards([card], {}, [], online, api_key=None)
    monkeypatch.delenv("WANDB_API_KEY", raising=False)
    tracking.log_scorecards([card], {}, [], online, api_key="secret-key-123")
    assert "secret-key-123" not in json.dumps([r.kw for r in fake_wandb.runs] + [r.summary for r in fake_wandb.runs])
    # the key file is outside the repository
    assert not tracking.SECRET_FILES or all(REPO not in p.parents for p in tracking.SECRET_FILES)
