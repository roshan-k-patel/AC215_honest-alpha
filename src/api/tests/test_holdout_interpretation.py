"""Known-data challenges to what a reserved-data pass can actually establish."""
import json

import pandas as pd
import pytest

from api.holdout import evaluate
from api.queue import QueueLauncher
from .test_holdout import fixture, refresh_fingerprint


def test_reversed_future_signal_fails_despite_optimistic_research_claim(tmp_path):
    s, rid, dataset, holdout = fixture(tmp_path)
    frame = pd.read_parquet(holdout)
    frame.ret_next *= -1  # research relation does not persist in reserved months
    frame.to_parquet(holdout)
    refresh_fingerprint(s, rid, dataset, holdout)
    claim_path = s.runs_dir / rid / "claim.json"
    claim = json.loads(claim_path.read_text())
    claim["claims"][0].update(t_stat=999.0, rationale="This will certainly persist.")
    claim_path.write_text(json.dumps(claim))
    before = claim_path.read_bytes()

    result = evaluate(s, rid)
    assert result["state"] == "completed"
    assert result["per_candidate"][0]["holdout_t"] < 0
    assert result["per_candidate"][0]["passes_holdout"] is False
    assert claim_path.read_bytes() == before  # history is not rewritten to fit validation
    assert evaluate(s, rid) == result
    with pytest.raises(ValueError, match="closed"):
        QueueLauncher(s).start(dataset, "try-until-it-passes")


def test_copied_predictor_can_replicate_without_a_separate_structural_effect(tmp_path):
    s, rid, dataset, holdout = fixture(tmp_path)
    folder = s.runs_dir / rid
    train_path = s.prepared_dir / dataset["dataset_hash"] / "cases/u-test/train.parquet"
    for path in (holdout, train_path):
        frame = pd.read_parquet(path)
        frame["V2"] = frame.V1  # return construction uses V1; V2 is just a copy
        frame.to_parquet(path)
    meta_path = folder / "input/case.json"
    meta = json.loads(meta_path.read_text())
    meta["candidates"].append({"variable": "V2"})
    meta_path.write_text(json.dumps(meta))
    claim_path = folder / "claim.json"
    claim = json.loads(claim_path.read_text())
    claim["claims"].append({**claim["claims"][0], "variable": "V2"})
    claim_path.write_text(json.dumps(claim))
    refresh_fingerprint(s, rid, dataset, holdout)

    result = evaluate(s, rid)
    assert result["state"] == "completed"
    first, copy = result["per_candidate"]
    assert first["passes_holdout"] and copy["passes_holdout"]
    assert first["holdout_t"] == copy["holdout_t"]
    assert "not causal identification" in result["interpretation"]
