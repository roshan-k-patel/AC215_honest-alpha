"""One frozen holdout batch per research family, for the trusted local queue.

A durable reservation is written before reading holdout rows. Failure consumes the
reservation; retries return that receipt, never recompute. No benchmark answer key
is used, and outcomes never modify the original research claim.
"""
from __future__ import annotations

import datetime as dt
import fcntl
import hashlib
import json
import re

import jsonschema
import numpy as np
import pandas as pd
from generator.stats import bonferroni_hurdle, long_short

from .queue import write_json


class HoldoutError(ValueError):
    pass


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def receipt_path(s, panel):
    return s.data_dir / 'validation' / (digest([s.team_id, panel]) + '.json')


def read(path):
    return json.loads(path.read_text())


def context(s, run_id):
    if not re.fullmatch(r'r-[a-zA-Z0-9_-]+', run_id):
        raise HoldoutError('Invalid investigation ID.')
    folder = s.runs_dir / run_id
    if not (folder / 'launch.json').is_file():
        raise HoldoutError('Holdout validation requires a local queued investigation.')
    launch = read(folder / 'launch.json')
    dh = launch.get('dataset_hash', '')
    if not re.fullmatch(r'[a-f0-9]{64}', dh):
        raise HoldoutError('Invalid prepared dataset identity.')
    prepared = s.prepared_dir / dh
    meta = read(folder / 'input/case.json')
    panel = meta.get('return_panel_id')
    if not panel:
        raise HoldoutError('No research-family identity.')
    return folder, launch, prepared, meta, receipt_path(s, panel)


def status(s, run_id):
    if not s.holdout_enabled:
        return {'state': 'unavailable', 'reason': 'Holdout evaluation is disabled.'}
    try:
        folder, launch, prepared, meta, path = context(s, run_id)
        if path.exists():
            receipt = read(path)
            return receipt if receipt['run_id'] == run_id else {
                'state': 'family_closed', 'run_id': receipt['run_id'],
                'reason': 'This research family has already opened its reserved data.'}
        run = read(folder / 'run.json')
        claim = read(folder / 'claim.json') if (folder / 'claim.json').exists() else {}
        if launch.get('state') != 'finished' or launch.get('process_error') or run.get('status') != 'done' or run.get('claim_valid') is not True or not claim.get('claims'):
            raise HoldoutError('A completed, valid investigation with findings is required.')
        return {'state': 'available', 'reason': 'One final batch per family. Opening it closes new queued research in this family.'}
    except (HoldoutError, OSError, ValueError, KeyError) as e:
        return {'state': 'unavailable', 'reason': str(e)}


def evaluate(s, run_id):
    if not s.holdout_enabled:
        raise HoldoutError('Holdout evaluation is disabled.')
    s.runs_dir.mkdir(parents=True, exist_ok=True)
    # Same lock as QueueLauncher: no competing publication while freezing.
    with (s.runs_dir / '.publish.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        folder, launch, prepared, meta, path = context(s, run_id)
        claim = read(folder / 'claim.json')
        if path.exists():
            old = read(path)
            if old['run_id'] != run_id or old['claim_hash'] != digest(claim):
                raise HoldoutError('Family already frozen for another claim snapshot.')
            return old
        if status(s, run_id)['state'] != 'available':
            raise HoldoutError(status(s, run_id)['reason'])
        run = read(folder / 'run.json')
        if run.get('family_id') != meta['return_panel_id'] + '|' + s.team_id:
            raise HoldoutError('Completed run belongs to a different research family.')
        case_id = meta['case_id']
        if not re.fullmatch(r'u-[a-zA-Z0-9_-]+', case_id):
            raise HoldoutError('Only prepared user datasets can be evaluated.')
        if claim.get('case_id') != case_id or run.get('case_id') != case_id:
            raise HoldoutError('Claim, run and dataset identity must agree.')
        jsonschema.validate(claim, read(s.schemas_dir / 'claim.schema.json'))
        candidates = {c['variable'] for c in meta['candidates']}
        seen = set()
        for c in claim['claims']:
            t = c['test']
            if c['variable'] not in candidates or c['variable'] in seen:
                raise HoldoutError('Unknown or duplicate claimed variable.')
            seen.add(c['variable'])
            if t.get('kind') != 'decile_long_short' or t.get('weighting', 'equal') != 'equal' or t.get('controls') or t.get('net_of') or not 2 <= t.get('n_groups', 10) <= 20:
                raise HoldoutError('Only equal-weight marginal long-short claims are supported.')
        manifest = read(prepared / 'prepare_manifest.json')
        if manifest['return_panel_id'] != meta['return_panel_id'] or manifest['dataset_fingerprint'] != run.get('dataset_fingerprint'):
            raise HoldoutError('Prepared data does not match the completed investigation.')
        for lp in s.runs_dir.glob('r-*/launch.json'):
            other = read(lp)
            if other.get('state') in ('queued', 'running', 'uncertain'):
                other_meta = read(lp.parent / 'input/case.json')
                if other_meta.get('return_panel_id') == meta['return_panel_id']:
                    raise HoldoutError('Finish or resolve other active investigations in this family first.')
        receipt = {
            'state': 'reserved', 'run_id': run_id, 'family_id': meta['return_panel_id'] + '|' + s.team_id,
            'claim_hash': digest(claim), 'frozen_claim': claim, 'dataset_fingerprint': manifest['dataset_fingerprint'],
            'manifest_hash': digest(manifest), 'research_code_commit': run.get('code_commit'),
            'validation_code_commit': s.git_commit, 'policy': 'one-batch-per-family-v1',
            'alpha': .05, 'hurdle': float(bonferroni_hurdle(len(claim['claims']), .05, False)),
            'months': manifest['split']['holdout'], 'direction_policy': 'one-sided in frozen direction; Bonferroni across frozen claims',
            'opened_at': dt.datetime.now(dt.timezone.utc).isoformat(), 'per_candidate': [],
            'interpretation': 'Marginal persistence on reserved data, not causal identification. Research is closed for this family.'}
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, receipt)  # fail closed before reading any reserved observation
        try:
            hp = prepared / 'holdout' / case_id / 'holdout.parquet'
            receipt['holdout_sha256'] = hashlib.sha256(hp.read_bytes()).hexdigest()
            df = pd.read_parquet(hp)
            lo, hi, _ = receipt['months']
            df = df.loc[df.month.between(lo, hi)]
            for c in claim['claims']:
                ls = long_short(df.month.to_numpy(), df[c['variable']].to_numpy(), df.ret_next.to_numpy(), c['test'].get('n_groups', 10))
                valid = ls.n_months >= 12 and np.isfinite(ls.t)
                t = float(ls.t) if valid else None
                signed = t if c['direction'] == 'positive' or t is None else -t
                receipt['per_candidate'].append({'variable': c['variable'], 'direction': c['direction'],
                    'holdout_t': t, 'n_months': int(ls.n_months), 'passes_holdout': bool(signed > receipt['hurdle']) if valid else None,
                    'reason': None if valid else 'Insufficient usable months (minimum 12) or undefined statistic.'})
            receipt['state'] = 'completed'
        except Exception:
            # Withhold partial statistics and never reopen automatically.
            receipt.update(state='failed', per_candidate=[], error='Evaluation failed after reservation; no automatic retry. Inspect server records.')
        write_json(path, receipt)
        return receipt
