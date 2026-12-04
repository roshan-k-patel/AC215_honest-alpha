"""A saved validation must remain visible without mislabeling other runs or outages."""
from dataclasses import replace
import json

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.db import MemoryRegistry
from api.holdout import evaluate, summaries
from api.queue import QueueLauncher
from .test_holdout import fixture, refresh_fingerprint


@pytest.mark.parametrize('reverse', [False, True])
def test_investigation_list_reports_saved_pass_or_failure_without_changing_claim(tmp_path, reverse):
    s, rid, ds, h = fixture(tmp_path)
    if reverse:
        frame = pd.read_parquet(h)
        frame.ret_next *= -1
        frame.to_parquet(h)
        refresh_fingerprint(s, rid, ds, h)
    client = TestClient(create_app(s, registry=MemoryRegistry()))
    assert client.get('/runs').json()[0]['holdout_validation'] == {'state': 'not_evaluated'}
    original = (s.runs_dir / rid / 'claim.json').read_bytes()
    evaluate(s, rid)
    # List view reads the saved result; it must not need the reserved rows again.
    h.unlink()
    listed = client.get('/runs').json()[0]
    assert listed['holdout_validation'] == {'state': 'completed', 'passed': int(not reverse), 'checked': 1, 'inconclusive': 0}
    assert (s.runs_dir / rid / 'claim.json').read_bytes() == original


def test_family_closure_is_not_validation_of_another_run(tmp_path):
    s, rid, ds, h = fixture(tmp_path)
    other = QueueLauncher(s).start(ds, 'second')['run_id']
    lp = s.runs_dir / other / 'launch.json'
    launch = json.loads(lp.read_text())
    launch['state'] = 'finished'
    lp.write_text(json.dumps(launch))
    evaluate(s, rid)
    assert summaries(s, [rid, other])[other] == {'state': 'family_closed', 'run_id': rid}


def test_unavailable_database_never_uses_saved_file_success(tmp_path, monkeypatch):
    s, rid, ds, h = fixture(tmp_path)
    evaluate(s, rid)
    def fail(*args):
        raise OSError('ledger unavailable')
    monkeypatch.setattr('api.holdout_ledger.HoldoutLedger.get_many', fail)
    assert summaries(replace(s, database_url='configured'), [rid]) == {rid: {'state': 'unavailable'}}


def test_failed_evaluation_and_disabled_validation_do_not_look_untested(tmp_path):
    s, rid, ds, h = fixture(tmp_path)
    h.write_bytes(b'invalid parquet')
    assert evaluate(s, rid)['state'] == 'failed'
    assert summaries(s, [rid])[rid] == {'state': 'failed'}
    assert summaries(replace(s, holdout_enabled=False), [rid])[rid] == {'state': 'unavailable'}


def test_undefined_holdout_statistics_are_inconclusive_not_failed_tests(tmp_path):
    s, rid, ds, h = fixture(tmp_path)
    frame = pd.read_parquet(h)
    frame['V1'] = float('nan')
    frame.to_parquet(h)
    refresh_fingerprint(s, rid, ds, h)
    assert evaluate(s, rid)['state'] == 'completed'
    assert summaries(s, [rid])[rid] == {'state': 'completed', 'passed': 0, 'checked': 1, 'inconclusive': 1}
