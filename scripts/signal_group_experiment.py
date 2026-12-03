#!/usr/bin/env python3
"""Frozen exploratory report-policy experiment; real model, unchanged statistical tests."""
import os
from pathlib import Path
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import httpx
import numpy as np
from ms4_live_evaluation import ROOT, CELLS, build_case, evaluate_one, Budget, write


def main():
    root=ROOT/'data/signal-groups-v1'; root.mkdir(parents=True,exist_ok=True)
    commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    plan={'seeds':list(range(73001,73011)), 'cells':CELLS, 'model':'openrouter/openai/gpt-4.1-mini',
          'threshold':.9,'code_commit':commit,'budget_usd':2,'comparison':'same baseline run, alternative group reporting; no statistical selection change'}
    pp=root/'plan.json'
    if pp.exists() and json.loads(pp.read_text())!=json.loads(json.dumps(plan)):raise RuntimeError('Frozen plan mismatch')
    write(pp,plan)
    cases=[build_case(root,m,r,s) for s in plan['seeds'] for m,r in CELLS]
    write(root/'cases-manifest.json',cases)
    budget=Budget(2,sum(json.loads(p.read_text()).get('usage',{}).get('cost_usd',0) or 0 for p in (root/'runs').glob('*/run.json')))
    os.environ['GIT_COMMIT']=commit
    env={**os.environ,'CASE_ROOTS':str(root/'cases'),'SCHEMAS_DIR':str(ROOT/'schemas'),'TI_MCP_OPEN':'1',
         'DATABASE_URL':os.environ['TEST_DATABASE_URL'],'TEAM_ID':'signal-group-study',
         'PYTHONPATH':os.pathsep.join([str(ROOT/'src/test_interface'),str(ROOT/'src/generator')])}
    for k in ['LLM_API_KEY','OPENAI_API_KEY','OPENROUTER_API_KEY','ANTHROPIC_API_KEY']:env.pop(k,None)
    port=18783
    with (root/'service.log').open('a') as log:
        server=subprocess.Popen([sys.executable,'-m','uvicorn','test_interface.app:create_app','--factory','--host','127.0.0.1','--port',str(port)],env=env,stdout=log,stderr=log)
        try:
            for _ in range(100):
                if server.poll() is not None:raise RuntimeError('service exited')
                try:
                    if httpx.get(f'http://127.0.0.1:{port}/health').status_code==200:break
                except httpx.HTTPError:pass
                time.sleep(.2)
            np.random.default_rng(33).shuffle(cases)
            rows=[]
            with ThreadPoolExecutor(max_workers=4) as pool:
                fs=[pool.submit(evaluate_one,root,c,'current',0,plan['model'],budget,port) for c in cases]
                for f in as_completed(fs):
                    row=f.result(); d=root/'runs'/row['run_id']
                    groups=json.loads((d/'stages/08_signal_groups.json').read_text()) if row['claim_valid'] else {'groups':[],'standalone_associations':[]}
                    truth=set(row['truth']); baseline=set(row['claimed'])
                    standalone={c['variable'] for c in groups['standalone_associations']}
                    row.update(group_report=groups,baseline_false=sorted(baseline-truth),baseline_true=sorted(baseline&truth),
                        standalone_false=sorted(standalone-truth),standalone_true=sorted(standalone&truth),
                        unsupported_groups=sum(not (set(g['members'])&truth) for g in groups['groups']),
                        ambiguous_groups=len(groups['groups']))
                    rows.append(row);write(root/'results.json',rows)
                    print(json.dumps({'completed':len(rows),'total':len(cases),'cost_usd':budget.spent}),flush=True)
        finally:
            server.terminate();server.wait(timeout=15)

if __name__=='__main__':main()
