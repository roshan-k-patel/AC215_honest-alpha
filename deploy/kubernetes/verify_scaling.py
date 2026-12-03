#!/usr/bin/env python3
"""Scale API 1 -> 2 -> 1 and probe both pods against a completed system-test run.

No reserved data is reopened: attempts must return the identical saved receipt.
Run after the browser suite in its dedicated verification namespace.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

CODE = '''import json,os,sys,urllib.request,urllib.error,uuid
run_id,dataset_hash,request_id=sys.argv[1:]
def request(path,body=None):
 headers={'Authorization':'Bearer '+os.environ['WRITE_ACCESS_TOKEN'],'Content-Type':'application/json'}
 req=urllib.request.Request('http://localhost:8000'+path,data=None if body is None else json.dumps(body).encode(),headers=headers)
 try:
  with urllib.request.urlopen(req,timeout=20) as r:return r.status,json.load(r)
 except urllib.error.HTTPError as e:return e.code,json.load(e)
assert request('/ready')[0]==200
status,duplicate=request('/runs',{'dataset_hash':dataset_hash,'request_id':request_id})
assert status==202 and duplicate['existing'] and duplicate['run_id']==run_id
status,denied=request('/runs',{'dataset_hash':dataset_hash,'request_id':str(uuid.uuid4())})
assert status==409 and 'closed' in denied['detail']
status,receipt=request('/runs/'+run_id+'/holdout',{})
assert status==200 and receipt['state']=='completed'
record=request('/runs/'+run_id+'/export')[1]
history=request('/datasets/'+dataset_hash+'/history')[1]
print(json.dumps({'run':record['run'],'tests':record['tests'],'claim':record['claim'],'validation':receipt,'history':history}))
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--context', required=True)
    parser.add_argument('--namespace', default='honest-alpha')
    parser.add_argument('--evidence', type=Path, default=Path('test-results/system-run.json'))
    args = parser.parse_args()
    saved = json.loads(args.evidence.read_text())
    if saved['validation']['state'] != 'completed':
        raise SystemExit('A completed one-shot validation is required before this check')
    baseline = saved['afterAdversarial']
    original_tests = saved['result']['tests']
    assert baseline['tests'][:len(original_tests)] == original_tests
    refusals = baseline['tests'][len(original_tests):]
    assert len(refusals) >= 2
    assert all(row['status'] == 'rejected' and row['looks'] == 0 and row['result'] is None for row in refusals)
    cmd = ['kubectl', '--context', args.context, '-n', args.namespace]
    def k(*arguments):
        return subprocess.run(cmd + list(arguments), check=True, text=True, capture_output=True).stdout
    nodes = json.loads(k('get', 'nodes', '-l', 'honest-alpha-storage=true', '-o', 'json'))['items']
    if len(nodes) != 1:
        raise SystemExit('Expected exactly one shared POSIX-storage node')
    deployment = json.loads(k('get', 'deployment/api', '-o', 'json'))
    before = deployment['spec']['replicas']
    report = {'initial_replicas': before, 'node': nodes[0]['metadata']['name']}
    try:
        k('scale', 'deployment/api', '--replicas=2')
        k('rollout', 'status', 'deployment/api', '--timeout=120s')
        pods = [p for p in json.loads(k('get', 'pods', '-l', 'app=api', '-o', 'json'))['items']
                if not p['metadata'].get('deletionTimestamp')]
        assert len(pods) == 2
        assert len({p['spec']['nodeName'] for p in pods}) == 1
        def check(pod):
            result = json.loads(k('exec', pod['metadata']['name'], '--', 'python', '-c', CODE,
                                  saved['runId'], saved['datasetHash'], saved['result']['launch']['request_id']))
            assert result['run'] == saved['result']['run']
            assert result['tests'] == baseline['tests']
            assert result['claim'] == saved['result']['claim']
            assert result['validation'] == saved['validation']
            assert result['history']['count_now'] == saved['history']['count_now']
            return {'pod': pod['metadata']['name'], 'passed': True, 'counted_looks': result['history']['count_now']}
        with ThreadPoolExecutor(max_workers=2) as pool:
            report['replica_checks'] = list(pool.map(check, pods))
    finally:
        k('scale', 'deployment/api', f'--replicas={before}')
        k('rollout', 'status', 'deployment/api', '--timeout=120s')
    report.update(restored_replicas=before, passed=True)
    output = args.evidence.parent / 'kubernetes-scaling.json'
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
