"""The one-machine deployment must run the same system as the Kubernetes render."""
import importlib.util
from pathlib import Path

import yaml

MACHINE = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location('kube_render', MACHINE.parent / 'kubernetes' / 'render.py')
kube = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kube)

PREFIX, TAG = '${IMAGE_PREFIX}', '${IMAGE_TAG}'
compose = yaml.safe_load((MACHINE / 'compose.yaml').read_text())
services = compose['services']
rendered = {(o['kind'], o['metadata']['name']): o for o in kube.render(PREFIX, 'TAG', mode='demo', commit=TAG)['items']}
APPS = {'api': 'api', 'test-interface': 'test-interface', 'worker': 'worker'}
ENV_FILES = {'postgres': ['./env/db.env'], 'api': ['./env/runtime.env'],
             'test-interface': ['./env/ti.env'], 'worker': ['./env/model.env']}


def container(name):
    kind = 'StatefulSet' if name == 'postgres' else 'Deployment'
    return rendered[kind, name]['spec']['template']['spec']['containers'][0]


def plain_env(name):
    return {e['name']: e['value'] for e in container(name)['env'] if 'value' in e}


def secret_env(name):
    return {e['name'] for e in container(name)['env'] if 'valueFrom' in e}


def mounts(service):
    out = {}
    for volume in service.get('volumes', []):
        parts = volume.split(':')
        out[parts[1]] = len(parts) > 2 and parts[2] == 'ro'
    return out


def test_the_same_four_services_and_nothing_else():
    assert set(services) == {'postgres', 'api', 'test-interface', 'worker'}


def test_images_follow_one_release_tag_and_match_kubernetes():
    for name in APPS:
        assert services[name]['image'] == container(name)['image'].replace(':TAG', ':' + TAG)
    assert services['postgres']['image'] == container('postgres')['image']


def test_settings_match_kubernetes():
    for name in list(APPS) + ['postgres']:
        assert {k: str(v) for k, v in services[name]['environment'].items()} == plain_env(name), name


def test_secrets_come_only_from_each_service_own_file():
    for name, files in ENV_FILES.items():
        assert services[name]['env_file'] == files, name
        assert not secret_env(name) & set(services[name]['environment']), name
    assert secret_env('worker') == {'LLM_API_KEY'}


def test_mounts_match_kubernetes():
    for name in APPS:
        expected = {m['mountPath']: bool(m.get('readOnly')) for m in container(name)['volumeMounts'] if m['name'] != 'tmp'}
        assert mounts(services[name]) == expected, name
        assert any(t.startswith('/tmp:') for t in services[name]['tmpfs']), name


def test_application_containers_are_locked_down_like_the_pods():
    for name in APPS:
        s = services[name]
        assert s['user'] == '1000:1000' and s['read_only'] is True, name
        assert s['cap_drop'] == ['ALL'] and 'no-new-privileges:true' in s['security_opt'], name
        assert s['restart'] == 'unless-stopped', name
    assert services['postgres']['user'] == '999:999' and services['postgres']['cap_drop'] == ['ALL']


def test_worker_reaches_only_the_test_interface_and_holds_no_data_or_database_access():
    worker = services['worker']
    assert worker['networks'] == ['tests']
    assert compose['networks']['tests'] == {'internal': True}
    assert set(services['test-interface']['networks']) == {'backend', 'tests'}
    assert services['postgres']['networks'] == ['backend'] and services['api']['networks'] == ['backend']
    assert '/data' not in mounts(worker) and 'DATABASE_URL' not in worker['environment']
    assert worker['entrypoint'] == container('worker')['command']
    grace = rendered['Deployment', 'worker']['spec']['template']['spec']['terminationGracePeriodSeconds']
    assert worker['stop_grace_period'] == f'{grace}s'


def test_only_the_api_listens_and_never_on_every_address():
    for name in ['postgres', 'test-interface', 'worker']:
        assert 'ports' not in services[name], name
    assert services['api']['ports'] == ['${BIND_IP}:8000:8000', '127.0.0.1:8000:8000']
