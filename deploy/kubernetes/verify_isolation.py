#!/usr/bin/env python3
"""Verify positive service paths and worker isolation on a policy-enforcing cluster.

Run on kind 0.33 locally and GKE Dataplane V2 before accepting a public release.
A cluster without NetworkPolicy enforcement must fail the negative controls.
"""
import argparse
import json
import subprocess

CODE = '''import json,socket,sys
host,port=sys.argv[1],int(sys.argv[2])
try:
 connection=socket.create_connection((host,port),timeout=4)
 connection.close()
 print(json.dumps({'connected':True}))
except OSError as e:
 print(json.dumps({'connected':False,'error':type(e).__name__}))
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--context', required=True)
    parser.add_argument('--namespace', default='honest-alpha')
    args = parser.parse_args()
    command = ['kubectl', '--context', args.context, '-n', args.namespace]
    # Positive controls ensure denial is not merely a broken destination or DNS.
    checks = [('api', 'postgres', 5432, True),
              ('api', 'test-interface', 8001, True),
              ('test-interface', 'postgres', 5432, True),
              ('worker', 'test-interface', 8001, True),
              ('worker', 'api', 80, False),
              ('worker', 'postgres', 5432, False)]
    rows = []
    for origin, target, port, expected in checks:
        result = subprocess.run(command + ['exec', f'deployment/{origin}', '--',
            'python', '-c', CODE, target, str(port)], check=True, capture_output=True, text=True)
        outcome = json.loads(result.stdout)
        # A name-resolution failure is not evidence of policy enforcement.
        passed = outcome['connected'] == expected and outcome.get('error') != 'gaierror'
        rows.append({'from': origin, 'to': target, 'port': port,
                     'expected_connected': expected, **outcome, 'passed': passed})
    print(json.dumps({'checks': rows, 'passed': all(r['passed'] for r in rows)}, indent=2))
    if not all(r['passed'] for r in rows):
        raise SystemExit('Network isolation failed. Do not accept this as an isolated public deployment.')


if __name__ == '__main__':
    main()
