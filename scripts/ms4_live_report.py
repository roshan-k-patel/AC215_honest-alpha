#!/usr/bin/env python3
"""Summarize frozen live runs; no model calls, no promotion or threshold tuning."""
import csv
import json
import math
from pathlib import Path
import statistics
import zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/ms4/evidence'
ARMS=['current','evidence_audit','no_conditional']

def wilson(k,n):
    z=1.95996398454
    p=k/n; d=1+z*z/n
    mid=(p+z*z/(2*n))/d; half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [mid-half,mid+half]

def main():
    root=ROOT/'data/ms4-live-v2-confirmation'
    rows=json.loads((root/'results.json').read_text())
    assert len(rows)==90, 'Do not report an incomplete confirmation as complete'
    primary=[r for r in rows if r['repeat']==0]
    totals=[]; cells=[]; repeats=[]; attrition=[]
    for arm in ARMS:
        rr=[r for r in primary if r['arm']==arm]
        totals.append({'arm':arm,'runs':len(rr),'valid':sum(r['claim_valid'] for r in rr),
            'false_claim_cases':sum(bool(r.get('false_claims')) for r in rr),
            'true_found':sum(len(r.get('true_found',[])) for r in rr), 'true_possible':sum(len(r['truth']) for r in rr),
            'cost_usd':sum(r.get('cost_usd') or 0 for r in rr),'median_seconds':statistics.median(r['wall_seconds'] for r in rr),
            'counted_looks':sum(r['looks'] or 0 for r in rr)})
        for mechanism,rho in sorted({(r['mechanism'],r['rho']) for r in rr}):
            cc=[r for r in rr if (r['mechanism'],r['rho'])==(mechanism,rho)]
            false=sum(bool(r.get('false_claims')) for r in cc)
            all_found=sum(bool(r['truth']) and set(r['truth'])<=set(r['claimed']) for r in cc)
            cells.append({'arm':arm,'mechanism':mechanism,'rho':rho,'n':len(cc),'false_claim_cases':false,
                'false_claim_wilson95':wilson(false,len(cc)),
                'all_true_found':all_found if mechanism!='null' else None,
                'all_true_wilson95':wilson(all_found,len(cc)) if mechanism!='null' else None,
                'future_claims':sum(len(r['future_passed']) for r in cc)})
        pairs=[]
        for r in rows:
            if r['arm']!=arm or r['repeat']!=1:continue
            first=next(p for p in rr if p['case_id']==r['case_id'])
            pairs.append({'case_id':r['case_id'],'claims_changed':set(first['claimed'])!=set(r['claimed']),
                          'looks_changed':first['looks']!=r['looks'], 'first':first['claimed'],'repeat':r['claimed']})
        repeats.append({'arm':arm,'pairs':pairs,'changed_claim_sets':sum(p['claims_changed'] for p in pairs),
                        'changed_test_counts':sum(p['looks_changed'] for p in pairs)})
        for stage in ['hypothesis','design','execution','audit','robustness','conditional','claim']:
            attrition.append({'arm':arm,'stage':stage,'genuine_candidates':sum(d['variable'] in r['truth'] and d['disposition_stage']==stage for r in rr for d in r['dispositions'])})
        attrition.append({'arm':arm,'stage':'failed_run','genuine_candidates':sum(len(r['truth']) for r in rr if not r['claim_valid'])})
    failures=[{k:r.get(k) for k in ['run_id','arm','case_id','repeat','error','stages_done']} for r in rows if not r['claim_valid']]
    cost=0; total_runs=0; calls=0
    roots=[ROOT/'data'/p for p in ['ms4-live-pilot','ms4-live-v2-pilot','ms4-live-v2-confirmation']]
    for folder in roots:
        for p in (folder/'runs').glob('*/run.json'):
            record=json.loads(p.read_text());cost+=record.get('usage',{}).get('cost_usd') or 0;total_runs+=1;calls+=record.get('counts',{}).get('model_calls',0)
    summary={'model':'openrouter/openai/gpt-4.1-mini','confirmation_plan':json.loads((root/'plan.json').read_text()),
        'all_study_runs':total_runs,'model_calls':calls,'all_study_cost_usd':cost,
        'failures':failures,'primary_totals':totals,'cell_results':cells,'repeatability':repeats,'genuine_attrition':attrition,
        'uncertainty':'Four independent seed blocks. Overall totals are descriptive, not 24 independent cases; Wilson intervals apply within each cell only. Repeats are not new datasets.'}
    (OUT/'live-evaluation-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    with (OUT/'live-confirmation-cases.csv').open('w') as f:
        fields=['case_id','mechanism','rho','seed','arm','repeat','run_id','status','claim_valid','claimed','truth','false_claims','true_found','future_passed','looks','cost_usd','wall_seconds']
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in sorted(rows,key=lambda r:(r['case_id'],r['arm'],r['repeat'])):
            w.writerow({k:json.dumps(r[k]) if isinstance(r.get(k),list) else r.get(k) for k in fields})
    with zipfile.ZipFile(OUT/'live-run-records.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for folder in roots:
            for name in ['plan.json','cases-manifest.json','results.json','ledger.json']:
                p=folder/name
                if p.exists():archive.write(p,str(p.relative_to(ROOT/'data')))
            for p in sorted((folder/'runs').rglob('*')):
                if p.is_file() and p.suffix in ['.json','.jsonl']:archive.write(p,str(p.relative_to(ROOT/'data')))
    lines=['# Real-model MS4 evaluation','',
        f'Executed {total_runs} real-model investigation attempts ({calls} model calls), costing ${cost:.6f} in recorded usage. The separate live browser demonstration is additional. No statistical threshold or backward-elimination rule changed.', '',
        'The first 18-run pilot abstained because fully anonymous definitions could not support the required economic hypothesis. Those records remain in the archive. The amended 18-run pilot supplied meaningful fixed definitions. Confirmation then used 24 fresh cases in three arms (72 primary runs), plus 18 repeated runs. All confirmation results are retained.', '',
        '## Primary confirmation results','',
        '| Arm | Valid / runs | Cases with a structurally false claim | Genuine variables retained / possible | Counted looks | Model cost | Median seconds |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for r in totals:lines.append(f"| {r['arm']} | {r['valid']}/{r['runs']} | {r['false_claim_cases']}/{r['runs']} | {r['true_found']}/{r['true_possible']} | {r['counted_looks']} | ${r['cost_usd']:.4f} | {r['median_seconds']:.1f} |")
    lines+=['','Overall totals are descriptive. Six mechanisms reuse each of four independent seed blocks; they are not 24 independent random datasets. Within-cell Wilson intervals and all denominators are in the JSON summary. Even 0/4 has an upper 95% Wilson bound of about 49%; this study cannot establish broad superiority.','',
        '## Difficult cases','', '| Mechanism / correlation | Arm | False-claim cases / 4 | All genuine variables retained / 4 | Later claims passing |','|---|---|---:|---:|---:|']
    for r in cells:lines.append(f"| {r['mechanism']} / {r['rho']} | {r['arm']} | {r['false_claim_cases']} | {r['all_true_found'] if r['all_true_found'] is not None else 'n/a'} | {r['future_claims']} |")
    lines+=['','The future-period checks are descriptive marginal replication of frozen claims, using the same sort/direction and research-final hurdle. They are not the production holdout scorer. No later observation reached the model or changed a claim. A copied predictor can replicate marginally without having a separate structural effect.','',
        'One current-arm run failed the hypothesis schema twice and stopped before any statistical test. It is retained in all denominators. Its two missing genuine findings explain the entire 24-versus-26 detection difference between current and evidence-audit arms; the audit stage was never reached in that failed run. Across all 23 pairs where both completed, their claim sets were identical. This is not evidence that the new audit wording improved detection.', '', '## Stage attrition and repeatability','', '| Arm | Stage | Genuine variables at final disposition |','|---|---|---:|']
    for r in attrition:
        if r['genuine_candidates']:lines.append(f"| {r['arm']} | {r['stage']} | {r['genuine_candidates']} |")
    for r in repeats:lines+=['',f"{r['arm']}: {r['changed_claim_sets']}/6 repeated cases changed claim sets; {r['changed_test_counts']}/6 changed counted-test totals. This small repeat sample does not establish deterministic behavior."]
    lines+=['','## Decision and limits','',
        'Keep the current audit prompt as the application default. This study does not justify claiming that the evidence-focused wording improves detection or false-claim control. Preserve the variant as a reproducible comparison. The substantive shipped changes are MCP execution, stronger failure handling, explicit per-candidate dispositions, and high-overlap attribution warnings in retained findings.', '',
        'High correlation limits identification: conditional elimination can select the copy or remove one of two genuine contributors. A retained predictive association is not a uniquely identified causal effect. The new R-squared warning makes that limitation visible; it does not magically fix it. The method and seven-stage architecture remain intact.', '',
        'This is one model on synthetic, strong-effect panels and four confirmation seed blocks. It is not real-market validation, a replacement for the registered MS3 study, or proof of universal harness superiority. No confirmatory set was used for prompt promotion or threshold tuning.', '',
        '## Reproduction and provenance','',
        '[Frozen study plan](live-evaluation-plan.md), [case-level CSV](evidence/live-confirmation-cases.csv), [machine-readable summary](evidence/live-evaluation-summary.json), and [full stage/transcript records](evidence/live-run-records.zip). Source and prompt hashes are recorded per run. Run `scripts/ms4_live_report.py` after extracting the archive under `data/` to regenerate the tables. The synthetic panels are deterministically generated by `scripts/ms4_live_evaluation.py`; the archive excludes credentials and data rows.', '',
        'All statistical execution used the standard MCP client over HTTP and the production test service with PostgreSQL persistence. The application demo separately verifies the browser, queue, isolated worker, stage views and export. Host-side benchmark orchestration is trusted and should not be described as a separate security sandbox.']
    (ROOT/'docs/ms4/live-evaluation.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(summary['primary_totals'],indent=2))

if __name__=='__main__':main()
