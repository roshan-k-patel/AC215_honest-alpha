"""The hypothesis_reason lever: a change to the structure of the JSON passed between the steps.

On (the baseline), a hypothesis is {variable, direction, reason}. Off, it is {variable, direction}:
the schema has no reason field, the role is not asked for one, the audit is given none and the claim
says none was asked for."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest
from conftest import Spy, run_harness, stage

from harness.config import (HarnessParams, _sha, canonical, load_prompts, load_schemas, prompt_version, prompts_sha,
                            schema_version)

# The baseline's key at origin/milestone3 (9ebf740), before this lever existed. Adding the lever must
# not move either value, or every earlier baseline run would stop being comparable with a new one.
BASELINE_PROMPT_VERSION = "harness:39087574b504:862ce279be15"
BASELINE_SCHEMA_VERSION = "harness:f88301fbf769"
OFF = ("--no-hypothesis-reason",)
HARNESS_DIR = Path(__file__).resolve().parents[1]
EARLIER_SWITCHES = ("net_of_claims", "direction_rule", "hypothesis_reason")


def test_with_the_lever_on_the_baseline_key_is_unchanged(env):
    on = HarnessParams()
    assert on.hypothesis_reason is True
    assert prompt_version(load_prompts(), on) == prompt_version(load_prompts(params=on), on) == BASELINE_PROMPT_VERSION
    assert schema_version(load_schemas()) == schema_version(load_schemas(hypothesis_reason=True)) == BASELINE_SCHEMA_VERSION
    # the default is left out of the parameter hash, as the earlier switches are
    earlier = {k: v for k, v in on.as_dict().items() if k not in EARLIER_SWITCHES}
    assert on.sha() == _sha(canonical(earlier)) and "hypothesis_reason" in on.as_dict()
    # a run with the lever on records exactly the baseline prompt hash
    _, out, run = run_harness(env)
    assert run["harness_params"]["hypothesis_reason"] is True
    assert run["prompt_version"] == BASELINE_PROMPT_VERSION
    assert "reason" in stage(out, "00_prompts.json")["hypothesis"]["text"]


def test_with_the_lever_off_both_halves_of_the_key_change():
    off = HarnessParams(hypothesis_reason=False)
    prompts = load_prompts(params=off)
    pv = prompt_version(prompts, off)
    assert pv != BASELINE_PROMPT_VERSION
    assert pv.split(":")[1] != BASELINE_PROMPT_VERSION.split(":")[1]      # another hypothesis prompt was sent
    assert pv.split(":")[2] != BASELINE_PROMPT_VERSION.split(":")[2]      # and the parameter is in the hash
    earlier = {k: v for k, v in HarnessParams().as_dict().items() if k not in EARLIER_SWITCHES}
    assert off.sha() == _sha(canonical({**earlier, "hypothesis_reason": False}))
    assert schema_version(load_schemas(hypothesis_reason=False)) != BASELINE_SCHEMA_VERSION
    # the prompt hash covers the four prompts that were sent: the no-reason text replaces the hypothesis text
    assert set(prompts) == {"hypothesis", "design", "audit", "robustness"}
    assert prompts["hypothesis"] == (HARNESS_DIR / "prompts" / "hypothesis_no_reason.md").read_text()
    assert prompts_sha(prompts) != prompts_sha(load_prompts())
    others = {k: v for k, v in prompts.items() if k != "hypothesis"}
    assert others == {k: v for k, v in load_prompts().items() if k != "hypothesis"}


def test_the_schema_without_reason_refuses_a_reason_and_accepts_its_absence():
    with_reason = {"hypotheses": [{"variable": "V1", "direction": "positive", "reason": "an idea"}]}
    without = {"hypotheses": [{"variable": "V1", "direction": "positive"}]}
    on, off = load_schemas()["hypotheses"], load_schemas(hypothesis_reason=False)["hypotheses"]
    jsonschema.validate(with_reason, on)
    jsonschema.validate(without, off)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(with_reason, off)          # extra fields are refused, so a reason cannot be slipped in
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(without, on)               # the baseline still requires one
    item = off["properties"]["hypotheses"]["items"]
    assert item["required"] == ["variable", "direction"] and set(item["properties"]) == {"variable", "direction"}
    assert item["additionalProperties"] is False
    # the shared file on disk is untouched: the variant is derived
    on_disk = json.loads((HARNESS_DIR.parents[1] / "schemas" / "hypotheses.schema.json").read_text())
    assert "reason" in on_disk["properties"]["hypotheses"]["items"]["properties"]


def test_a_run_with_the_lever_off_completes_and_no_step_sees_a_reason(env):
    spy = Spy(log=env.mem)
    code, out, run = run_harness(env, model=spy, extra=OFF)
    assert code == 0 and run["status"] == "done" and run["claim_valid"] is True and run["n_claims"] == 1
    assert run["harness_params"]["hypothesis_reason"] is False
    _, _, base = run_harness(env, run_id="r-bbbb")
    assert run["prompt_version"] != base["prompt_version"] and run["schema_version"] != base["schema_version"]
    hyps = stage(out, "01_hypotheses.json")["output"]["hypotheses"]
    assert hyps and all(set(h) == {"variable", "direction"} for h in hyps)
    # the role was sent the no-reason prompt and the no-reason schema
    first = spy.calls[0]
    assert first["role"] == "hypothesis" and "reason" not in first["system"]
    assert "reason" not in first["schema"]["properties"]["hypotheses"]["items"]["properties"]
    assert stage(out, "00_prompts.json")["hypothesis"]["text"] == first["system"]
    # the design and audit inputs carry no reason
    design = next(c for c in spy.calls if c["role"] == "design")["payload"]
    assert all("reason" not in h for h in design["hypotheses"])
    audit = next(c for c in spy.calls if c["role"] == "audit")["payload"]
    assert audit["tests"] and all("reason" not in t for t in audit["tests"])
    claim = json.loads((out / "claim.json").read_text())
    assert [c["rationale"] for c in claim["claims"]] == ["No reason was asked for before the tests."]


def test_with_the_lever_off_a_hypothesis_that_carries_a_reason_stops_the_run_closed(env):
    sneaks = {"hypotheses": [{"variable": "V1", "direction": "positive", "reason": "an idea"}]}
    code, out, run = run_harness(env, model=Spy({"hypothesis": sneaks}, env.mem), extra=OFF)
    assert code == 1 and run["status"] == "failed" and "schema" in run["error"]
    assert not (out / "claim.json").exists() and env.mem.rows == []            # refused before any test
    # the same answer without the reason is accepted
    bare = {"hypotheses": [{"variable": "V1", "direction": "positive"}]}
    code, out, run = run_harness(env, run_id="r-bbbb", model=Spy({"hypothesis": bare}, env.mem), extra=OFF)
    assert code == 0 and [c["variable"] for c in json.loads((out / "claim.json").read_text())["claims"]] == ["V1"]


def test_the_opposite_sign_sentence_still_leads_the_rationale(env):
    wrong = {"hypotheses": [{"variable": "V1", "direction": "negative"}]}
    code, out, _ = run_harness(env, model=Spy({"hypothesis": wrong, "robustness": {"checks": []}}, env.mem),
                               extra=(*OFF, "--direction-rule", "two_sided"))
    claim = json.loads((out / "claim.json").read_text())["claims"][0]
    assert code == 0 and claim["direction"] == "positive"
    assert claim["rationale"] == ("The data showed the opposite sign to the one predicted. "
                                  "No reason was asked for before the tests.")


def test_the_setting_comes_from_the_environment_and_the_flag_wins():
    assert HarnessParams.from_env({}).hypothesis_reason is True
    assert HarnessParams.from_env({"HARNESS_HYPOTHESIS_REASON": "0"}).hypothesis_reason is False
    assert HarnessParams.from_env({"HARNESS_HYPOTHESIS_REASON": "1"}).hypothesis_reason is True
    assert HarnessParams.from_env({"HARNESS_HYPOTHESIS_REASON": "1"}, hypothesis_reason=False).hypothesis_reason is False
    with pytest.raises(ValueError):
        HarnessParams.from_env({"HARNESS_HYPOTHESIS_REASON": "maybe"})
    with pytest.raises(ValueError):
        HarnessParams(hypothesis_reason="no")
    # three switches: eight combinations, eight distinct parameter hashes
    keys = {HarnessParams(hypothesis_reason=r, net_of_claims=n, direction_rule=d).sha()
            for r in (True, False) for n in (True, False) for d in ("pre_registered", "two_sided")}
    assert len(keys) == 8


def test_every_prompt_folder_has_a_no_reason_prompt_that_differs_only_in_the_reason():
    folders = [HARNESS_DIR / "prompts", *sorted(p for p in (HARNESS_DIR / "prompt_variants").iterdir() if p.is_dir())]
    assert len(folders) >= 3
    for d in folders:
        full, bare = (d / "hypothesis.md").read_text(), (d / "hypothesis_no_reason.md").read_text()
        assert "`reason`" in full and "reason" not in bare, d
        assert "`variable`" in bare and "`direction`" in bare
        assert bare.strip().endswith("Answer with one JSON object and nothing else.")
        # a run from this folder loads the right one for each setting
        assert load_prompts(d, HarnessParams(hypothesis_reason=False))["hypothesis"] == bare
        assert load_prompts(d, HarnessParams())["hypothesis"] == full
