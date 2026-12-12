#!/usr/bin/env python3
"""Create credentials once; never rotate an existing database implicitly.

The operator token is read from OPERATOR_TOKEN_FILE. Optional model credentials
are read from LLM_API_KEY. Values are passed to kubectl on stdin, never in argv.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--context', required=True)
    parser.add_argument('--namespace', default='honest-alpha')
    args = parser.parse_args()
    command = ['kubectl', '--context', args.context, '-n', args.namespace]
    token = Path(os.environ['OPERATOR_TOKEN_FILE']).read_text().strip()
    if len(token) < 32:
        raise SystemExit('Operator token must be at least 32 characters')
    present = subprocess.run(command + ['get', 'secrets', '-o', 'json'], check=True, capture_output=True)
    names = {s['metadata']['name'] for s in json.loads(present.stdout)['items']}
    expected = {'database-admin', 'runtime', 'model-provider'}
    if names & expected:
        if expected <= names:
            print('Existing credentials retained. Use an explicit credential rotation procedure to change them.')
            return
        raise SystemExit('Partial existing credentials: reconcile before proceeding; nothing was rotated.')
    admin, app = secrets.token_urlsafe(36), secrets.token_urlsafe(36)
    for name, values in [
        ('database-admin', {'POSTGRES_PASSWORD': admin, 'APP_DB_PASSWORD': app}),
        ('runtime', {'DATABASE_URL': f'postgresql://app:{app}@postgres:5432/honest_alpha', 'WRITE_ACCESS_TOKEN': token}),
        ('model-provider', {'LLM_API_KEY': os.environ.get('LLM_API_KEY', '')})]:
        payload = {'apiVersion': 'v1', 'kind': 'Secret', 'metadata': {'name': name, 'namespace': args.namespace},
                   'type': 'Opaque', 'stringData': values}
        subprocess.run(command + ['create', '-f', '-'], input=json.dumps(payload), text=True,
                       check=True, stdout=subprocess.DEVNULL)
    print('Created database, operator and model credentials without displaying their values.')


if __name__ == '__main__':
    main()
