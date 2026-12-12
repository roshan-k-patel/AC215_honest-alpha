#!/usr/bin/env python3
"""Render auditable Kubernetes resources without embedding any credentials.

The bounded deployment uses one labeled storage node and POSIX disks. API and
test-service replicas share those disks on that node; the worker stays singleton.
This is not a multi-node storage/queue adapter or a high-availability deployment.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]


def render(prefix, tag, namespace='honest-alpha', storage_class=None, mode='demo',
           model='', public=False, hostname='', commit=None):
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,62}', namespace):
        raise ValueError('Invalid Kubernetes namespace')
    if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}', tag):
        raise ValueError('Invalid image tag')
    if mode == 'live' and not model:
        raise ValueError('Live mode requires a pinned model')
    if mode == 'live' and public and not hostname:
        raise ValueError('Public live mode requires a hostname and HTTPS certificate')
    if hostname and not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?', hostname):
        raise ValueError('Invalid hostname')
    resources = []
    def add(kind, name, spec=None, **fields):
        versions = {'Deployment': 'apps/v1', 'StatefulSet': 'apps/v1',
                    'NetworkPolicy': 'networking.k8s.io/v1', 'Ingress': 'networking.k8s.io/v1',
                    'ManagedCertificate': 'networking.gke.io/v1', 'BackendConfig': 'cloud.google.com/v1'}
        obj = {'apiVersion': versions.get(kind, 'v1'), 'kind': kind,
               'metadata': {'name': name, **({'namespace': namespace} if kind != 'Namespace' else {}),
                            'labels': {'app.kubernetes.io/part-of': 'honest-alpha'}}}
        if spec is not None:
            obj['spec'] = spec
        obj.update(fields)
        resources.append(obj)
        return obj
    add('Namespace', namespace)
    schemas = {p.name: p.read_text() for p in (ROOT / 'schemas').glob('*.json')}
    sql = {p.name: p.read_text() for p in (ROOT / 'db').glob('*.sql')}
    add('ConfigMap', 'schemas', data=schemas)
    add('ConfigMap', 'database-init', data=sql)
    schema_hash = hashlib.sha256(json.dumps(schemas, sort_keys=True).encode()).hexdigest()
    for name, size in [('prepared', '10Gi'), ('runs', '10Gi'), ('database', '10Gi')]:
        add('PersistentVolumeClaim', name, {'accessModes': ['ReadWriteOnce'],
            'resources': {'requests': {'storage': size}},
            **({'storageClassName': storage_class} if storage_class else {})})
    def secret(name, key, secret_name='runtime'):
        return {'name': name, 'valueFrom': {'secretKeyRef': {'name': secret_name, 'key': key}}}
    def env(values):
        return [{'name': key, 'value': str(value)} for key, value in values.items()]
    def mount(name, path, readonly=False):
        return {'name': name, 'mountPath': path, **({'readOnly': True} if readonly else {})}
    def volume(name):
        if name in ('schemas', 'database-init'):
            return {'name': name, 'configMap': {'name': name}}
        return {'name': name, 'persistentVolumeClaim': {'claimName': name}}
    def probe(path, port):
        return {'httpGet': {'path': path, 'port': port}, 'periodSeconds': 5, 'timeoutSeconds': 3}
    security = {'allowPrivilegeEscalation': False, 'readOnlyRootFilesystem': True,
                'capabilities': {'drop': ['ALL']}, 'seccompProfile': {'type': 'RuntimeDefault'}}
    def workload(name, image, variables, mounts, replicas=1, port=None, command=None):
        container = {'name': name, 'image': image, 'imagePullPolicy': 'IfNotPresent',
                     'env': variables, 'volumeMounts': mounts + [mount('tmp', '/tmp')],
                     'securityContext': security,
                     'resources': {'requests': {'cpu': '100m', 'memory': '256Mi'},
                                   'limits': {'cpu': '2', 'memory': '2Gi'}}}
        if command:
            container['command'] = command
        if port:
            container['ports'] = [{'name': 'http', 'containerPort': port}]
            container['startupProbe'] = {**probe('/health', port), 'failureThreshold': 60}
            container['readinessProbe'] = probe('/ready' if name == 'api' else '/health', port)
            container['livenessProbe'] = {**probe('/live' if name == 'api' else '/health', port), 'failureThreshold': 6}
        spec = {'replicas': replicas, 'selector': {'matchLabels': {'app': name}},
                'strategy': {'type': 'Recreate'} if name == 'worker' else
                            {'type': 'RollingUpdate', 'rollingUpdate': {'maxSurge': 1, 'maxUnavailable': 0}},
                'template': {'metadata': {'labels': {'app': name},
                                         'annotations': {'honest-alpha/schema-sha256': schema_hash}},
                             'spec': {'automountServiceAccountToken': False,
                                      'nodeSelector': {'honest-alpha-storage': 'true'},
                                      'securityContext': {'runAsNonRoot': True, 'runAsUser': 1000,
                                                          'runAsGroup': 1000, 'fsGroup': 1000,
                                                          'fsGroupChangePolicy': 'OnRootMismatch'},
                                      'terminationGracePeriodSeconds': 600 if name == 'worker' else 30,
                                      'containers': [container],
                                      'volumes': [volume(n) for n in sorted({m['name'] for m in mounts})] +
                                                 [{'name': 'tmp', 'emptyDir': {'sizeLimit': '256Mi'}}]}}}
        add('Deployment', name, spec)
        return spec['template']['spec']

    database = {'serviceName': 'postgres', 'replicas': 1, 'selector': {'matchLabels': {'app': 'postgres'}},
        'template': {'metadata': {'labels': {'app': 'postgres'}}, 'spec': {
            'automountServiceAccountToken': False, 'nodeSelector': {'honest-alpha-storage': 'true'},
            'securityContext': {'runAsUser': 999, 'runAsGroup': 999, 'fsGroup': 999},
            'terminationGracePeriodSeconds': 60,
            'containers': [{'name': 'postgres', 'image': 'pgvector/pgvector:0.8.1-pg17',
                'env': env({'POSTGRES_USER': 'honest', 'POSTGRES_DB': 'honest_alpha',
                            'APP_DB_USER': 'app', 'PGDATA': '/var/lib/postgresql/data/pgdata'}) +
                       [secret('POSTGRES_PASSWORD', 'POSTGRES_PASSWORD', 'database-admin'),
                        secret('APP_DB_PASSWORD', 'APP_DB_PASSWORD', 'database-admin')],
                'ports': [{'containerPort': 5432}],
                'volumeMounts': [mount('database', '/var/lib/postgresql/data'),
                                 mount('database-init', '/docker-entrypoint-initdb.d', True)],
                'resources': {'requests': {'cpu': '100m', 'memory': '256Mi'},
                              'limits': {'cpu': '1', 'memory': '1Gi'}},
                'readinessProbe': {'exec': {'command': ['sh', '-c',
                    "psql -U honest -d honest_alpha -tAc 'select 1 from holdout_results limit 0' >/dev/null"]},
                    'periodSeconds': 5},
                'securityContext': {'allowPrivilegeEscalation': False, 'capabilities': {'drop': ['ALL']}}}],
            'volumes': [volume('database'), volume('database-init')]}}}
    add('StatefulSet', 'postgres', database)
    add('Service', 'postgres', {'selector': {'app': 'postgres'}, 'ports': [{'port': 5432, 'targetPort': 5432}]})
    common = {'TEAM_ID': 'honest-alpha-cloud', 'GIT_COMMIT': commit or tag}
    api = workload('api', f'{prefix}/api:{tag}', env({**common, 'DATA_DIR': '/data', 'RUNS_DIR': '/runs',
        'SCHEMAS_DIR': '/schemas', 'SPECS_DIR': '/specs', 'SAMPLE_DIR': '/sample',
        'ENABLE_RUN_QUEUE': '1', 'ENABLE_HOLDOUT': '1', 'HARNESS_DEMO': '1' if mode == 'demo' else '0',
        'LLM_MODEL': model, 'MAX_PENDING_RUNS': '3', 'MAX_TOTAL_RUNS': '100'}) +
        [secret('DATABASE_URL', 'DATABASE_URL'), secret('WRITE_ACCESS_TOKEN', 'WRITE_ACCESS_TOKEN')],
        [mount('prepared', '/data'), mount('runs', '/runs'), mount('schemas', '/schemas', True)], port=8000)
    ti = workload('test-interface', f'{prefix}/test-interface:{tag}', env({**common,
        'CASE_ROOTS': '/data/prepared', 'SCHEMAS_DIR': '/schemas', 'TI_MCP_OPEN': '1'}) +
        [secret('DATABASE_URL', 'DATABASE_URL')],
        [mount('prepared', '/data', True), mount('schemas', '/schemas', True)], port=8001)
    for pod in [api, ti]:
        pod['initContainers'] = [{'name': 'wait-database', 'image': 'pgvector/pgvector:0.8.1-pg17',
            'command': ['sh', '-c', 'until psql "$DATABASE_URL" -tAc "select 1 from holdout_results limit 0" >/dev/null 2>&1; do sleep 2; done'],
            'env': [secret('DATABASE_URL', 'DATABASE_URL')], 'securityContext': security,
            'resources': {'requests': {'cpu': '10m', 'memory': '32Mi'}, 'limits': {'cpu': '100m', 'memory': '64Mi'}}}]
    worker = workload('worker', f'{prefix}/harness:{tag}', env({**common, 'RUNS_DIR': '/runs',
        'TEST_INTERFACE_URL': 'http://test-interface:8001', 'TEST_INTERFACE_TRANSPORT': 'mcp',
        'SCHEMAS_DIR': '/schemas', 'HARNESS_MAX_OUTPUT_TOKENS': '4096', 'LLM_MODEL': model,
        'LLM_BASE_URL': 'https://openrouter.ai/api/v1'}) + [secret('LLM_API_KEY', 'LLM_API_KEY', 'model-provider')],
        [mount('runs', '/runs'), mount('schemas', '/schemas', True)], command=['python', '-m', 'harness.worker'])
    worker['initContainers'] = [{'name': 'wait-test-service', 'image': f'{prefix}/harness:{tag}',
        'command': ['python', '-c',
            "import time,urllib.request\nwhile True:\n try:\n  urllib.request.urlopen('http://test-interface:8001/health', timeout=3);break\n except Exception:time.sleep(2)"],
        'securityContext': security}]
    api_service = add('Service', 'api', {'selector': {'app': 'api'},
        'type': 'NodePort' if hostname else 'LoadBalancer' if public else 'ClusterIP',
        'ports': [{'name': 'http', 'port': 80, 'targetPort': 8000}]})
    add('Service', 'test-interface', {'selector': {'app': 'test-interface'},
        'ports': [{'port': 8001, 'targetPort': 8001}]})
    if hostname:
        api_service['metadata']['annotations'] = {'cloud.google.com/backend-config': '{"default":"api"}',
                                                  'cloud.google.com/neg': '{"ingress":true}'}
        add('BackendConfig', 'api', {'healthCheck': {'type': 'HTTP', 'requestPath': '/ready', 'port': 8000},
                                     'timeoutSec': 120})
        add('ManagedCertificate', 'api', {'domains': [hostname]})
        ingress = add('Ingress', 'api', {'rules': [{'host': hostname, 'http': {'paths': [
            {'path': '/', 'pathType': 'Prefix', 'backend': {'service': {'name': 'api', 'port': {'number': 80}}}}]}}]})
        ingress['metadata']['annotations'] = {'kubernetes.io/ingress.class': 'gce',
            'networking.gke.io/managed-certificates': 'api'}
    # The worker has neither a raw-data volume nor permission to reach API/DB.
    add('NetworkPolicy', 'default-deny', {'podSelector': {}, 'policyTypes': ['Ingress', 'Egress']})
    dns = {'to': [{'namespaceSelector': {'matchLabels': {'kubernetes.io/metadata.name': 'kube-system'}}}],
           'ports': [{'protocol': 'UDP', 'port': 53}, {'protocol': 'TCP', 'port': 53}]}
    def peer(name):
        return {'podSelector': {'matchLabels': {'app': name}}}
    def port(value):
        return [{'protocol': 'TCP', 'port': value}]
    for name, listen, callers, targets in [
        ('api', 8000, None, [('postgres', 5432), ('test-interface', 8001)]),
        ('test-interface', 8001, ['worker', 'api'], [('postgres', 5432)]),
        ('postgres', 5432, ['api', 'test-interface'], []),
        ('worker', None, [], [('test-interface', 8001)])]:
        ingress = [] if listen is None else [{'ports': port(listen),
            **({'from': [peer(c) for c in callers]} if callers is not None else {})}]
        egress = [dns] + [{'to': [peer(t)], 'ports': port(p)} for t, p in targets]
        if name == 'worker' and mode == 'live':
            egress.append({'to': [{'ipBlock': {'cidr': '0.0.0.0/0',
                'except': ['10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '169.254.0.0/16']}}], 'ports': port(443)})
        add('NetworkPolicy', name, {'podSelector': {'matchLabels': {'app': name}},
            'policyTypes': ['Ingress', 'Egress'], 'ingress': ingress, 'egress': egress})
    return {'apiVersion': 'v1', 'kind': 'List', 'items': resources}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prefix', required=True)
    p.add_argument('--tag', required=True)
    p.add_argument('--namespace', default='honest-alpha')
    p.add_argument('--storage-class')
    p.add_argument('--mode', choices=['demo', 'live'], default='demo')
    p.add_argument('--model', default='')
    p.add_argument('--public', action='store_true')
    p.add_argument('--hostname', default='')
    p.add_argument('--commit')
    print(json.dumps(render(**vars(p.parse_args())), indent=2))
