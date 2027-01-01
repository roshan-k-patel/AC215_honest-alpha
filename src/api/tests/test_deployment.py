"""Readiness, concurrent preparation and bounded queue contracts for deployment."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import threading

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.db import MemoryRegistry
from api.queue import QueueLauncher
from api.uploads import Upload, UploadService, UploadConflict
from .test_api import SAMPLE
from .test_queue import prepared
from .test_workspace import settings


def test_operator_access_covers_every_write_route_and_keeps_reads_public(tmp_path):
    s = replace(settings(tmp_path), write_access_token='operator-test-token', queue_enabled=True)
    client = TestClient(create_app(s))
    assert client.get('/capabilities').json()['write_access_required'] is True
    assert 'operator-test-token' not in client.get('/health').text
    for path in ['/datasets', '/runs', '/runs/r-abc/holdout', '/ingest']:
        for method in ['post', 'put', 'delete']:
            assert getattr(client, method)(path).status_code == 401
    assert client.post('/runs', json={}, headers={'Authorization': 'Bearer incorrect'}).status_code == 401
    assert client.post('/runs', json={}, headers={'Authorization': 'Bearer operator-test-token'}).status_code == 422
    assert client.get('/').status_code == 200


def test_access_check_accepts_the_right_code_and_changes_nothing(tmp_path):
    s = replace(settings(tmp_path), write_access_token='operator-test-token', queue_enabled=True)
    db = MemoryRegistry()
    client = TestClient(create_app(s, registry=db))
    before = (client.get('/runs').json(), client.get('/datasets').json(), sorted(p.name for p in tmp_path.rglob('*')))
    assert client.post('/access').status_code == 401
    assert client.post('/access', headers={'Authorization': 'Bearer incorrect'}).status_code == 401
    assert client.post('/access', headers={'Authorization': 'operator-test-token'}).status_code == 401
    ok = client.post('/access', headers={'Authorization': 'Bearer operator-test-token'})
    assert ok.status_code == 200 and ok.json() == {'ok': True}
    assert 'operator-test-token' not in ok.text
    assert client.get('/access').status_code == 405
    after = (client.get('/runs').json(), client.get('/datasets').json(), sorted(p.name for p in tmp_path.rglob('*')))
    assert after == before


def test_access_check_passes_when_no_code_is_set(tmp_path):
    client = TestClient(create_app(settings(tmp_path), registry=MemoryRegistry()))
    assert client.get('/capabilities').json()['write_access_required'] is False
    assert client.post('/access').json() == {'ok': True}


def test_database_outage_removes_readiness_without_killing_process(tmp_path, monkeypatch):
    db = MemoryRegistry()
    client = TestClient(create_app(settings(tmp_path), registry=db))
    assert client.get('/ready').status_code == 200
    monkeypatch.setattr(db, 'ping', lambda: False)
    assert client.get('/ready').status_code == 503
    def unavailable():
        raise ConnectionError('unavailable')
    monkeypatch.setattr(db, 'ping', unavailable)
    assert client.get('/ready').status_code == 503
    assert client.get('/live').status_code == 200


def test_simultaneous_preparation_is_published_once(tmp_path):
    s = settings(tmp_path)
    up = Upload(data=(SAMPLE / 'panel.csv').read_bytes(),
                dictionary=(SAMPLE / 'dictionary.csv').read_bytes(),
                hypotheses=(SAMPLE / 'hypotheses.yaml').read_bytes())
    barrier = threading.Barrier(4)
    def ingest(_):
        service = UploadService(s, MemoryRegistry())
        barrier.wait(timeout=20)
        return service.ingest(up)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(ingest, range(4)))
    assert sum(not r['existing'] for r in results) == 1
    assert len({r['dataset_hash'] for r in results}) == 1
    original = (s.prepared_dir / results[0]['dataset_hash'] / 'prepare_manifest.json').read_bytes()
    with pytest.raises(UploadConflict):
        UploadService(s, MemoryRegistry()).ingest(replace(up, hypotheses=b'[]'))
    assert (s.prepared_dir / results[0]['dataset_hash'] / 'prepare_manifest.json').read_bytes() == original


def test_queue_limits_are_atomic_and_duplicates_remain_readable(tmp_path):
    s = replace(settings(tmp_path), max_pending_runs=2, max_total_runs=3)
    dataset = prepared(s)
    def start(i):
        try:
            return QueueLauncher(s).start(dataset, str(i))
        except ValueError:
            return None
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(start, range(6)))
    assert sum(r is not None for r in results) == 2
    for path in s.runs_dir.glob('r-*/launch.json'):
        receipt = json.loads(path.read_text())
        assert QueueLauncher(s).start(dataset, receipt['request_id'])['existing']
        receipt['state'] = 'finished'
        path.write_text(json.dumps(receipt))
    assert start(8) is not None
    with pytest.raises(ValueError, match='investigation limit'):
        QueueLauncher(s).start(dataset, '9')
