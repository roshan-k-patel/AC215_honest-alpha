"""Deployment invariants, especially where a superficially valid YAML is unsafe."""
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('kube_render', Path(__file__).parents[1] / 'render.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def objects(**kwargs):
    return {(o['kind'], o['metadata']['name']): o for o in module.render('example/honest-alpha', 'abcdef', **kwargs)['items']}


def test_worker_has_no_raw_data_or_database_credentials_and_cannot_overlap_rollout():
    resources = objects()
    worker = resources['Deployment', 'worker']['spec']
    assert worker['replicas'] == 1 and worker['strategy']['type'] == 'Recreate'
    pod = worker['template']['spec']
    assert pod['automountServiceAccountToken'] is False
    container = pod['containers'][0]
    assert {m['name'] for m in container['volumeMounts']} == {'runs', 'schemas', 'tmp'}
    assert 'DATABASE_URL' not in {e['name'] for e in container['env']}
    assert pod['nodeSelector'] == {'honest-alpha-storage': 'true'}
    egress = resources['NetworkPolicy', 'worker']['spec']['egress']
    assert all('postgres' not in json.dumps(rule) and '"api"' not in json.dumps(rule) for rule in egress)
    api_egress = resources['NetworkPolicy', 'api']['spec']['egress']
    assert any('test-interface' in json.dumps(rule) for rule in api_egress)


def test_every_deployed_image_is_pinned_to_the_same_release_and_storage_is_shared():
    resources = objects()
    for service in ['api', 'worker', 'test-interface']:
        pod = resources['Deployment', service]['spec']['template']['spec']
        assert pod['containers'][0]['image'].endswith(':abcdef')
        assert pod['nodeSelector'] == {'honest-alpha-storage': 'true'}
    for name in ['runs', 'prepared', 'database']:
        assert resources['PersistentVolumeClaim', name]['spec']['accessModes'] == ['ReadWriteOnce']
    assert 'Secret' not in {kind for kind, name in resources}


def test_live_configuration_requires_model_and_secure_public_address():
    with pytest.raises(ValueError, match='pinned model'):
        objects(mode='live')
    with pytest.raises(ValueError, match='HTTPS'):
        objects(mode='live', model='openai/gpt-4.1-mini', public=True)
    resources = objects(mode='live', model='openai/gpt-4.1-mini', public=True, hostname='research.example.edu')
    assert ('ManagedCertificate', 'api') in resources
    assert resources['Service', 'api']['spec']['type'] == 'NodePort'
    api = resources['Deployment', 'api']['spec']['template']['spec']['containers'][0]
    assert any(e['name'] == 'WRITE_ACCESS_TOKEN' and 'valueFrom' in e for e in api['env'])


def test_unsafe_resource_identifiers_are_rejected():
    with pytest.raises(ValueError):
        objects(namespace='bad/namespace')
    with pytest.raises(ValueError):
        objects(hostname='https://example.edu')
