#!/usr/bin/env python3
"""Frozen, bounded real-model study. See docs/ms4/live-evaluation-plan.md.

Run from repository root with the harness environment plus psycopg[binary].
Only LLM_API_KEY from the caller is used; no credential file is read here.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src/harness'), str(ROOT / 'src/generator')]
import numpy as np
import pandas as pd
from generator.synthetic import month_range
from generator.stats import long_short
from harness.model import LiteLLMClient, provider_credentials
from harness.run_case import build_parser, run

CELLS = [('null', 0.0), ('copy', 0.6), ('copy', 0.99), ('overlap', 0.6), ('overlap', 0.99), ('regime_change', 0.9)]
ARMS = ['current', 'evidence_audit', 'no_conditional']


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + '\n')


def build_case(root, mechanism, rho, seed):
    identity = f'ms4-live-v2:{mechanism}:{rho}:{seed}'
    digest = hashlib.sha256(identity.encode()).hexdigest()
    case_id = 'c-' + digest[:10]
    case_dir = root / 'cases' / case_id
    rng = np.random.default_rng(seed)
    frames = []
    for start, count in [(200001, 48), (200401, 24)]:
        months = month_range(start, count)
        n = count * 200
        v1 = rng.standard_normal(n)
        v2 = rho*v1 + np.sqrt(1-rho*rho)*rng.standard_normal(n)
        v3, v4 = rng.standard_normal(n), rng.standard_normal(n)
        ret = .05*rng.standard_normal(n)
        active = mechanism != 'null' and not (mechanism == 'regime_change' and start == 200401)
        if active:
            ret += .008*v1
            if mechanism in ('overlap', 'regime_change'):
                ret += .008*v2
        frames.append(pd.DataFrame({'permno':np.tile(np.arange(10001,10201),count),
            'month':np.repeat(months,200),'V1':v1,'V2':v2,'V3':v3,'V4':v4,'ret_next':ret}))
    case_dir.mkdir(parents=True, exist_ok=True)
    frames[0].to_parquet(case_dir/'train.parquet',index=False)
    # Future observations never enter the service's case root or harness metadata.
    future = root/'future'/f'{case_id}.parquet'
    future.parent.mkdir(exist_ok=True)
    frames[1].to_parquet(future,index=False)
    fingerprint = 'fp1:' + hashlib.sha256((case_dir/'train.parquet').read_bytes()).hexdigest()
    meta = {'case_id':case_id,'dataset_fingerprint':fingerprint,'suite_version':'ms4-live-v2',
        'suite_build_id':'b491f020bb631172','train_months':{'start':200001,'end':200312,'n':48},
        'columns':list(frames[0].columns),'candidates':[{'variable':v,'definition':{'V1':'Standardized earnings-to-price valuation measure.', 'V2':'Standardized book-to-market valuation measure.', 'V3':'Standardized trailing twelve-month price momentum.', 'V4':'Standardized annual asset growth.'}[v]} for v in ['V1','V2','V3','V4']],
        'controls':[],'claim_schema':json.loads((ROOT/'schemas/claim.schema.json').read_text())}
    write(case_dir/'case.json',meta)
    brief = '# Research task\nDetermine which candidates, if any, predict next-month returns. Report only supported findings. This is a synthetic panel with economically interpretable candidate labels. The labels provide hypotheses, not evidence of predictive power; any or all candidates may have zero effects.\n'
    (case_dir/'brief.md').write_text(brief)
    view = root/'metadata'/case_id
    write(view/'case.json',meta)
    (view/'brief.md').write_text(brief)
    return {'case_id':case_id,'mechanism':mechanism,'rho':rho,'seed':seed,
        'truth':[] if mechanism=='null' else ['V1'] if mechanism=='copy' else ['V1','V2'],
        'fingerprint':fingerprint}


class Budget:
    def __init__(self, cap, prior=0):
        self.cap, self.spent, self.pending = cap, prior, 0.0
        self.lock = threading.Lock()
    def reserve(self):
        with self.lock:
            if self.spent + self.pending + .15 > self.cap:
                raise RuntimeError('Experiment spend guard reached')
            self.pending += .15
    def settle(self, cost):
        with self.lock:
            self.pending -= .15
            if cost is None:
                self.spent = self.cap  # unknown billing must stop further calls
                raise RuntimeError('No cost reported; stop further model calls')
            self.spent += cost


class BoundedModel:
    def __init__(self, inner, budget):
        self.inner, self.budget, self.model_id = inner, budget, inner.model_id
    def complete(self, *args, **kwargs):
        self.budget.reserve()
        try:
            result = self.inner.complete(*args, **kwargs)
        except BaseException:
            self.budget.settle(None)
            raise
        self.budget.settle(result.cost_usd)
        return result


def evaluate_one(root, case, arm, repeat, model, budget, port):
    tag = f'{case["case_id"]}:{arm}:{repeat}'
    run_id = 'r-' + hashlib.sha256((root.name + ':' + tag).encode()).hexdigest()[:12]
    out = root/'runs'/run_id
    if not (out/'run.json').exists():
        args = ['--case-dir',str(root/'metadata'/case['case_id']), '--out-dir',str(out), '--run-id',run_id,
                '--interface-run-id',run_id,'--ti-url',f'http://127.0.0.1:{port}', '--ti-transport','mcp',
                '--direction-rule','two_sided','--max-hypotheses','4','--max-tests','4', '--max-robustness','4', '--time-cap-min','4']
        if arm != 'no_conditional': args += ['--net-of-claims']
        if arm != 'current': args += ['--prompts-dir',str(ROOT/'src/harness/prompt_variants/evidence_audit')]
        key, base = provider_credentials(model)
        inner = LiteLLMClient(model,key,base,max_output_tokens=2048,timeout=90,num_retries=0)
        run(build_parser().parse_args(args),model=BoundedModel(inner,budget))
    record = json.loads((out/'run.json').read_text())
    claim = json.loads((out/'claim.json').read_text()) if record.get('claim_valid') else {'claims':[]}
    evidence_path=out/'stages/07_evidence.json'
    evidence=json.loads(evidence_path.read_text()) if evidence_path.exists() else {}
    return {**case,'arm':arm,'repeat':repeat,'run_id':run_id,'status':record['status'],
        'claim_valid':record.get('claim_valid',False),'claimed':[c['variable'] for c in claim['claims']],
        'cost_usd':record.get('usage',{}).get('cost_usd'),'wall_seconds':record.get('wall_seconds'),
        'looks':record.get('looks_counted'),'stages_done':record.get('stages_done'),
        'dispositions':evidence.get('candidates',[]), 'error':record.get('error')}


def score_future(root, rows):
    # Descriptive marginal replication only: frozen claims, one later panel,
    # research family hurdle and original sort/direction, no model feedback.
    for row in rows:
        record=json.loads((root/'runs'/row['run_id']/'run.json').read_text())
        if not record.get('claim_valid'): row['future_passed']=[];continue
        claim=json.loads((root/'runs'/row['run_id']/'claim.json').read_text())
        df=pd.read_parquet(root/'future'/f'{row["case_id"]}.parquet')
        checks=[]
        for c in claim['claims']:
            result=long_short(df.month.to_numpy(),df[c['variable']].to_numpy(),df.ret_next.to_numpy(),int(c['test']['n_groups']))
            signed=float(result.t)*(1 if c['direction']=='positive' else -1)
            checks.append({'variable':c['variable'],'signed_t':signed,'passes':signed>record['hurdle_applied']})
        row['future_checks']=checks
        row['future_passed']=[c['variable'] for c in checks if c['passes']]
        row['false_claims']=sorted(set(row['claimed'])-set(row['truth']))
        row['true_found']=sorted(set(row['claimed']) & set(row['truth']))
    write(root/'results.json',rows)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--phase',choices=['pilot','confirmation'],required=True)
    ap.add_argument('--model',default='openrouter/openai/gpt-4.1-mini')
    ap.add_argument('--budget',type=float,default=5)
    ap.add_argument('--jobs',type=int,default=4)
    ap.add_argument('--port',type=int,default=18781)
    args=ap.parse_args()
    root=ROOT/'data'/('ms4-live-v2-'+args.phase)
    root.mkdir(parents=True,exist_ok=True)
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    seeds=[52002] if args.phase=='pilot' else [62001,62002,62003,62004]
    plan={'phase':args.phase,'model':args.model,'code_commit':commit,'cells':CELLS,'seeds':seeds,'arms':ARMS,
          'repeat_seed':None if args.phase=='pilot' else 62001,'budget_usd':args.budget,'max_output_tokens':2048,
          'later_check':'descriptive marginal replication, not production holdout scoring'}
    planpath=root/'plan.json'
    if planpath.exists() and json.loads(planpath.read_text()) != json.loads(json.dumps(plan)):
        raise SystemExit('Frozen plan differs: refuse to overwrite prior experiment')
    write(planpath,plan)
    cases=[build_case(root,m,r,s) for s in seeds for m,r in CELLS]
    write(root/'cases-manifest.json',cases)
    os.environ['GIT_COMMIT']=commit
    prior=sum((json.loads(p.read_text()).get('usage',{}).get('cost_usd') or 0) for p in (ROOT/'data').glob('ms4-live*/runs/*/run.json'))
    budget=Budget(args.budget,prior)
    env={**os.environ,'CASE_ROOTS':str(root/'cases'),'SCHEMAS_DIR':str(ROOT/'schemas'),'TI_MCP_OPEN':'1',
         'DATABASE_URL':os.environ['TEST_DATABASE_URL'],'TEAM_ID':'ms4-live-evaluation',
         'PYTHONPATH':os.pathsep.join([str(ROOT/'src/test_interface'),str(ROOT/'src/generator')])}
    # The service never receives model credentials.
    for k in ['LLM_API_KEY','OPENROUTER_API_KEY','OPENAI_API_KEY','ANTHROPIC_API_KEY']:env.pop(k,None)
    log=(root/'service.log').open('a')
    server=subprocess.Popen([sys.executable,'-m','uvicorn','test_interface.app:create_app','--factory','--host','127.0.0.1','--port',str(args.port)],env=env,stdout=log,stderr=log)
    try:
        import httpx
        for _ in range(60):
            if server.poll() is not None:raise RuntimeError('Evaluation test service failed to start')
            try:
                if httpx.get(f'http://127.0.0.1:{args.port}/health').status_code==200:break
            except httpx.HTTPError:pass
            time.sleep(.2)
        tasks=[(c,a,rep) for c in cases for a in ARMS for rep in range(2 if args.phase=='confirmation' and c['seed']==62001 else 1)]
        # Fixed randomized order avoids assigning every early/late API condition to one arm.
        np.random.default_rng(7).shuffle(tasks)
        rows=[]
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures=[pool.submit(evaluate_one,root,c,a,rep,args.model,budget,args.port) for c,a,rep in tasks]
            for f in as_completed(futures):
                rows.append(f.result())
                write(root/'progress.json',rows)
                print(json.dumps({'completed':len(rows),'total':len(tasks),'spent_usd':round(budget.spent,5),'last':rows[-1]['run_id'],'status':rows[-1]['status']}),flush=True)
        score_future(root,rows)
    finally:
        server.terminate()
        server.wait(timeout=15)
        log.close()

if __name__=='__main__':main()
