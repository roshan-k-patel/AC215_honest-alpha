#!/usr/bin/env python3
"""Milestone 2 demo preparation. Standard library only; no model calls by default.

check: offline bundle validation. stage: copy recorded evidence without overwriting.
doctor: read-only readiness checks. rehearse: exercise local services; --retrieval
explicitly permits an embeddings request through the configured API.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = Path('docs/demo/manifest.json')
SAMPLE = Path('src/generator/examples/user_upload')
QUERY = 'which runs claimed earnings_yield V3 and what analysis did they run'


class DemoError(Exception):
    pass


def read_json(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def settings(root=ROOT):
    """Only read non-secret settings. Never evaluate shell or dotenv expansion."""
    out = {}
    p = root / '.env'
    if p.exists():
        for line in p.read_text().splitlines():
            key, sep, val = line.partition('=')
            if sep and key.strip() in {'API_PORT', 'TI_PORT', 'SUITE_VERSION'}:
                out[key.strip()] = val.strip().strip('"\'')
    return out


def local_url(value):
    p = urllib.parse.urlparse(value)
    if (p.scheme != 'http' or p.hostname not in {'localhost', '127.0.0.1', '::1'}
            or p.username or p.password or p.query or p.fragment or p.path not in {'', '/'}):
        raise DemoError('Demo endpoints must be local HTTP origins without credentials or a path.')
    try:
        p.port
    except ValueError as e:
        raise DemoError('Invalid demo port.') from e
    return value.rstrip('/')


def urls(args, root=ROOT):
    conf = settings(root)
    def port(key, default):
        v = conf.get(key, str(default))
        if not v.isdigit() or not 1 <= int(v) <= 65535:
            raise DemoError(f'{key} must be an integer port.')
        return v
    return (local_url(args.api_url or 'http://127.0.0.1:' + port('API_PORT', 8000)),
            local_url(args.ti_url or 'http://127.0.0.1:' + port('TI_PORT', 8001)))


def request(base, path, body=None, content_type='application/json', timeout=30, allow_error=None):
    headers = {}
    if isinstance(body, dict):
        body = json.dumps(body).encode()
    if body is not None:
        headers['Content-Type'] = content_type
    req = urllib.request.Request(base + path, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == allow_error:
            return json.load(e)
        # Do not echo arbitrary server errors or request bodies into a shareable report.
        raise DemoError(f'{path.split("?")[0]} returned HTTP {e.code}; inspect the local service log.') from None
    except (OSError, ValueError) as e:
        raise DemoError(f'{base}{path.split("?")[0]} unavailable ({type(e).__name__}).') from None


def check_bundle(root=ROOT):
    m = read_json(root / MANIFEST)
    for rel, expected in m['files'].items():
        p = root / rel
        if Path(rel).is_absolute() or '..' in Path(rel).parts or not p.is_file():
            raise DemoError(f'Missing or unsafe bundle path: {rel}')
        if sha(p) != expected:
            raise DemoError(f'Bundle checksum changed: {rel}; review the evidence before updating the manifest.')
    for item in m['recorded_runs']:
        r = read_json(root / item['source_dir'] / 'run.json')
        if r['run_id'] != item['run_id'] or r['status'] != 'done' or not r['claim_valid']:
            raise DemoError('Recorded run identity, completion, or schema validity failed.')
    card = read_json(root / 'evidence/v2/scorecard.json')
    g = next(g for g in card if g['key']['brief_framing'] == 'neutral')
    t = g['tiers']
    if sum(v['n_cases'] for v in t.values()) != 40:
        raise DemoError('Expected forty distinct neutral pilot cases.')
    before = sum(t[i]['detections'] for i in ('1', '2', '3'))
    after = sum(t[i]['detections_after_holdout'] for i in ('1', '2', '3'))
    if (before, after) != (25, 20):
        raise DemoError('Detection totals changed; review the slides and prep guide.')
    outcome = read_json(root / 'evidence/v2/outcome.json')
    v = next(x for x in outcome['per_candidate'] if x['claimed'])
    if v['variable'] != 'V10' or v['passes_holdout'] is not False:
        raise DemoError('Recorded null-case verdict changed.')
    html = (root / 'docs/slides/milestone2.html').read_text()
    if html.count('<section class="slide ') != 6:
        raise DemoError('Expected the six-slide Milestone 2 presentation.')
    return {'verified_files': len(m['files']), 'neutral_cases': 40,
            'true_detections_before': before, 'true_detections_after': after,
            'null_false_claims_before': t['0']['false_positive_rate'],
            'null_false_claims_after': t['0']['false_positive_rate_after_holdout'],
            'worked_training_t': v['recomputed_t'], 'worked_holdout_t': v['holdout_t']}


def stage_recorded(root=ROOT):
    """Preflight every destination before copying. Never replace an existing file."""
    check_bundle(root)
    m = read_json(root / MANIFEST)
    copies = []
    for item in m['recorded_runs']:
        for name in item['files']:
            if Path(name).name != name:
                raise DemoError('Recorded files must be basenames.')
            src = root / item['source_dir'] / name
            dst = root / 'data/runs' / item['run_id'] / name
            parents = [dst, *dst.parents]
            if any(p.is_symlink() for p in parents if p == root or root in p.parents) or not dst.resolve().is_relative_to(root.resolve() / 'data/runs'):
                raise DemoError(f'Refusing a symlink destination: {dst.name}')
            if dst.exists() and sha(dst) != sha(src):
                raise DemoError(f'Existing run differs: {item["run_id"]}/{name}. Preserve it and use a separate clone.')
            copies.append((src, dst))
    copied = 0
    for src, dst in copies:
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            # Exclusive creation protects existing files even if state changes after preflight.
            with dst.open('xb') as f:
                f.write(src.read_bytes())
            copied += 1
    return {'copied_files': copied, 'recorded_run_ids': [x['run_id'] for x in m['recorded_runs']],
            'note': 'Recorded evidence, not a new model run. Original IDs and metadata preserved.'}


def doctor(args, root=ROOT):
    checks = []
    def add(name, ok, detail, required=True):
        checks.append({'check': name, 'status': 'PASS' if ok else ('FAIL' if required else 'WARN'), 'detail': detail})
    try:
        add('committed bundle', True, check_bundle(root))
    except (DemoError, OSError, ValueError) as e:
        add('committed bundle', False, str(e))
    add('settings file', (root / '.env').exists(), 'Create .env from .env.example; keep secrets outside Git.')
    secret_path = Path(args.secrets_file) if args.secrets_file else root.parent / 'secrets/honest-alpha.env'
    add('private secrets file', secret_path.is_file(), 'Standard path is ../secrets/honest-alpha.env. Never print it.', required=False)
    for name in ('docker', 'make', 'uv'):
        add(name, shutil.which(name) is not None, 'Required for the standard live stack.')
    try:
        subprocess.run(['docker', 'info', '--format', '{{.ServerVersion}}'], check=True, capture_output=True, timeout=8)
        add('Docker engine', True, 'Reachable.')
    except (OSError, subprocess.SubprocessError):
        add('Docker engine', False, 'Start Docker Desktop.')
    api, ti = urls(args, root)
    for name, base, field, expected in [('API', api, 'registry', 'PostgresRegistry'), ('test interface', ti, 'log', 'PostgresLog')]:
        try:
            h = request(base, '/health', timeout=5)
            ok = h.get('ok') is True and h.get(field) == expected and h.get('db', True) is True
            add(name, ok, {'url': base, 'backend': h.get(field), 'source_commit': h.get('git_commit')})
            if name == 'API':
                source = read_json(root / MANIFEST)['application_source_commit']
                head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
                add('running API source', h.get('git_commit') in (source, head),
                    'Rebuild/recreate images if source differs; version 0.1.0 alone does not identify the code.')
        except DemoError as e:
            add(name, False, str(e))
    suite = settings(root).get('SUITE_VERSION', 'v1')
    needed = ['suite_manifest.json', 'cases', 'holdout', 'answer_keys']
    available = all((root / 'data/suite' / suite / n).exists() for n in needed)
    add('canonical suite for fresh make run', available,
        f'Configured {suite}; authenticated dvc pull is required for a new benchmark run.', required=args.full)
    if args.full:
        add('DVC executable', shutil.which('dvc') is not None, 'Install DVC with GCS support.')
        # make baseline checks LLM_API_KEY in this file, not just in the shell.
        has_key = False
        if secret_path.is_file():
            has_key = any(k.strip() == 'LLM_API_KEY' and bool(v.strip().strip('"\''))
                          for k, sep, v in (x.partition('=') for x in secret_path.read_text().splitlines()) if sep)
        add('model key for standard make run', has_key,
            'Presence check only. Standard make baseline requires LLM_API_KEY in the private secrets file.')
    print(json.dumps({'mode': 'full benchmark readiness' if args.full else 'app plus recorded-evidence readiness', 'checks': checks}, indent=2))
    return 1 if any(c['status'] == 'FAIL' for c in checks) else 0


def multipart(root=ROOT):
    boundary = 'honest-alpha-' + uuid.uuid4().hex
    parts = []
    for field, name in [('data', 'panel.csv'), ('dictionary', 'dictionary.csv'), ('hypotheses', 'hypotheses.yaml')]:
        parts += [f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode(),
                  (root / SAMPLE / name).read_bytes(), b'\r\n']
    parts.append(f'--{boundary}--\r\n'.encode())
    return b''.join(parts), 'multipart/form-data; boundary=' + boundary


def rehearse(args, root=ROOT):
    check_bundle(root)
    api, ti = urls(args, root)
    health = request(api, '/health')
    if health.get('registry') != 'PostgresRegistry' or health.get('db') is not True:
        raise DemoError('The API must use the real Postgres backend for this rehearsal.')
    if request(ti, '/health').get('log') != 'PostgresLog':
        raise DemoError('The test interface must use the real Postgres log.')
    body, content_type = multipart(root)
    upload = request(api, '/datasets', body, content_type)
    case_id, family = upload['case_id'], upload['family_id']
    report = {'kind': 'live application rehearsal with recorded model evidence', 'api': api, 'test_interface': ti,
              'dataset_id': case_id, 'upload_existing': upload['existing'],
              'api_source_commit': health.get('git_commit')}
    family_path = '/families/' + urllib.parse.quote(family, safe='')
    start = request(ti, family_path)['looks_so_far']
    # The public request schema requires r- followed only by hexadecimal digits.
    prefix = 'r-' + uuid.uuid4().hex[:10]
    def test(variables, run):
        return request(ti, '/tests', {'run_id': run, 'case_id': case_id, 'variables': variables,
                                     'direction': 'positive', 'test': {'kind': 'decile_long_short'}})
    a, b = test(['V1', 'V2'], prefix + 'a'), test(['V3'], prefix + 'b')
    repeated = test(['V2', 'V1'], prefix + 'b')
    rejected = request(ti, '/tests', {'run_id': prefix + 'b', 'case_id': case_id,
                       'variables': ['V999'], 'direction': 'positive',
                       'test': {'kind': 'decile_long_short'}}, allow_error=422)
    if rejected.get('status') != 'rejected' or rejected.get('counted') is not False:
        raise DemoError('Unknown candidate was not rejected without counting.')
    final = request(ti, family_path)['looks_so_far']
    if a['family_id'] != b['family_id'] or repeated['repeat_of'] is None or repeated['looks_this_call'] != 0:
        raise DemoError('Cross-run family or duplicate suppression failed.')
    if final != start + a['looks_this_call'] + b['looks_this_call']:
        raise DemoError('Family count changed unexpectedly; avoid concurrent rehearsals on the same dataset.')
    group = next((g for g in request(api, '/log')['groups'] if g['family_id'] == family), None)
    if group is None or group['count_now'] != final or not group['n_repeats'] or not group['n_rejected']:
        raise DemoError('The API cannot see committed test counts/repeats/rejections. Check the shared database and transaction boundaries.')
    report['counted_tests'] = {'family_id': family, 'initial_count': start, 'new_looks': final-start,
                               'final_count': final, 'repeat_added': repeated['looks_this_call'],
                               'hurdle': b['hurdle'], 'run_ids': [prefix+'a', prefix+'b'],
                               'rejected_added': 0, 'visible_through_independent_api': True}
    for item in read_json(root / MANIFEST)['recorded_runs']:
        rd = request(api, '/runs/' + item['run_id'])
        if (rd.get('run') or {}).get('run_id') != item['run_id']:
            raise DemoError('Stage recorded runs before rehearsal: python scripts/demo.py stage')
    report['recorded_runs_visible'] = True
    if args.retrieval:
        # Only ingest the user-upload run. It has no benchmark suite version to misregister.
        item = next(x for x in read_json(root / MANIFEST)['recorded_runs'] if x['ingest_for_live_retrieval'])
        if read_json(root / item['source_dir'] / 'run.json')['case_id'] != case_id:
            raise DemoError('The sample upload no longer matches the recorded user case.')
        ingested = request(api, '/ingest', {'runs': item['run_id']}, timeout=180)
        result = request(api, '/ask?' + urllib.parse.urlencode({'q': QUERY, 'k': 8}), timeout=120)
        if result.get('embed_model') != 'text-embedding-3-small' or not result.get('hits'):
            raise DemoError('Retrieval needs nonempty real embedding results. Hashing is a test fallback, not the live embedding demo.')
        source = next((h for h in result['hits'] if h['run_id'] == item['run_id']), None)
        if source is None:
            raise DemoError('No hit from the staged source run. Inspect the live query results before presenting.')
        report['retrieval'] = {'query': QUERY, 'embed_model': result['embed_model'], 'ingest': ingested,
                               'source_run': source['run_id'], 'source_event': source['seq'], 'hits': len(result['hits'])}
    else:
        report['retrieval'] = 'NOT CHECKED: use --retrieval to make a real embeddings request.'
    report['utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    out = root / 'data/demo/rehearsal.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    return 0


def agent(args, root=ROOT):
    """Fresh real model on the synthetic upload, through the existing baseline image.

    The key is inherited in memory or read by Compose from an existing private
    file. Never create a credential file, print a value, or reuse a run directory.
    This deliberately does not score a user upload against benchmark answer keys.
    """
    check_bundle(root)
    api, _ = urls(args, root)
    body, ctype = multipart(root)
    up = request(api, '/datasets', body, ctype)
    case = root / 'data/prepared' / up['dataset_hash'] / 'cases' / up['case_id']
    if not case.resolve().is_relative_to((root / 'data/prepared').resolve()) or not (case / 'case.json').is_file():
        raise DemoError('Prepared sample is not available in this local checkout.')
    private = Path(args.secrets_file).expanduser() if args.secrets_file else root.parent / 'secrets/honest-alpha.env'
    if not private.is_file():
        raise DemoError('An existing private secrets file is required; use --secrets-file. No key is written by this helper.')
    private_values = {}
    for line in private.read_text().splitlines():
        k, sep, v = line.partition('=')
        if sep and k.strip() and not k.lstrip().startswith('#'):
            private_values[k.strip()] = v.strip().strip('"\'')
    key = os.environ.get('LLM_API_KEY') or os.environ.get('OPENAI_API_KEY') or private_values.get('LLM_API_KEY')
    if not key:
        raise DemoError('No model key present in the process or private file.')
    run_id = 'r-' + uuid.uuid4().hex[:10]
    out = root / 'data/runs' / run_id
    out.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, LLM_API_KEY=key, UID=str(os.getuid()), GID=str(os.getgid()),
               GIT_COMMIT=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
               CASE=str(case), BRIEFS=str(case), RUN_DIR=str(out))
    cmd = ['docker', 'compose', '--env-file', str(root / '.env'), '--env-file', str(private),
           '-f', str(root / 'compose.yaml'), '--profile', 'jobs', 'run', '--rm', 'baseline',
           '--case-dir', '/case', '--out-dir', '/run', '--run-id', run_id,
           '--framing', 'neutral', '--time-cap-min', '8', '--max-iterations', '40']
    redactions = sorted({key, *(v for v in private_values.values() if len(v) >= 6)}, key=len, reverse=True)
    print(f'Fresh real coding-agent run: {run_id}. This may incur model API charges.', flush=True)
    log_dir = root / 'data/demo'
    log_dir.mkdir(parents=True, exist_ok=True)
    with (log_dir / (run_id + '.log')).open('w') as log:
        proc = subprocess.Popen(cmd, cwd=root, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for line in proc.stdout:
            for value in redactions:
                line = line.replace(value, '[REDACTED]')
            print(line, end='', flush=True)
            log.write(line)
        code = proc.wait()
    if code or not (out / 'run.json').is_file():
        raise DemoError(f'Agent job failed; inspect the redacted log under data/demo/{run_id}.log.')
    run = read_json(out / 'run.json')
    if run.get('status') != 'done' or run.get('claim_valid') is not True:
        raise DemoError(f'{run_id} did not finish with a schema-valid claim. Inspect its original artifacts.')
    result = {k: run.get(k) for k in ('run_id', 'case_id', 'status', 'model_id', 'code_commit', 'wall_seconds', 'counts', 'usage', 'claim_valid', 'n_claims')}
    result.update({'kind': 'fresh real model on synthetic user upload; no benchmark holdout verdict',
                   'url': api + '/run.html?id=' + run_id})
    if args.retrieval:
        result['ingest'] = request(api, '/ingest', {'runs': run_id}, timeout=180)
        hits = request(api, '/ask?' + urllib.parse.urlencode({'q': QUERY, 'k': 8}), timeout=120)
        result['retrieval_source_found'] = any(h['run_id'] == run_id for h in hits.get('hits', []))
        if hits.get('embed_model') != 'text-embedding-3-small' or not result['retrieval_source_found']:
            raise DemoError('Real run completed, but the retrieval query did not return it; inspect the log search.')
    (log_dir / 'agent.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['check', 'stage', 'doctor', 'rehearse', 'agent', 'evidence'])
    p.add_argument('--api-url', help='Local API origin. Default reads API_PORT from .env.')
    p.add_argument('--ti-url', help='Local test-interface origin. Default reads TI_PORT from .env.')
    p.add_argument('--secrets-file', help='Existing private file for doctor presence checks or the agent job; values never printed.')
    p.add_argument('--full', action='store_true', help='Doctor also requires DVC data and the model key for a fresh benchmark run.')
    p.add_argument('--retrieval', action='store_true', help='Rehearse performs real embedding ingest/query calls; may incur API cost.')
    args = p.parse_args(argv)
    try:
        if args.command == 'doctor': return doctor(args)
        if args.command == 'rehearse': return rehearse(args)
        if args.command == 'agent': return agent(args)
        if args.command == 'stage': out = stage_recorded()
        elif args.command == 'check': out = check_bundle()
        else:
            out = {'mode': 'RECORDED EVIDENCE, not a live execution', 'measurements': check_bundle(),
                   'provenance': read_json(ROOT / MANIFEST)['recorded_runs']}
        print(json.dumps(out, indent=2))
        return 0
    except (DemoError, OSError, ValueError, KeyError, StopIteration) as e:
        print('Demo check failed: ' + str(e), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
