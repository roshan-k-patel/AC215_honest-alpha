from pathlib import Path
import json,math,tempfile,time,importlib.util
from statistics import NormalDist
import numpy as np
from scipy.stats import norm,t as student_t
from generator.stats import long_short
from scorer.score import score_run
from test_interface.config import Settings
from test_interface.cases import CaseStore
from test_interface.log import MemoryLog
from test_interface.service import TestService

root=Path.cwd();report={'source_commit':'02072debdd5aa4320f9bad082f425c14c978ef07'}
# Current canonical counting code, isolated in-memory log, actual prepared demo data.
service=TestService(Settings(case_roots=(root/'data/prepared',),schemas_dir=root/'schemas',database_url=None,team_id='audit'),CaseStore((root/'data/prepared',)),MemoryLog())
def request(variables):return {'case_id':'u-9ee3fa9cb1','run_id':'r-a1','variables':variables,'direction':'positive','test':{'kind':'decile_long_short'}}
a=service.run(request(['V1','V2'])).body;b=service.run(request(['V1'])).body
report['elementwise_repeat']={'first_variables':['V1','V2'],'second_variables':['V1'],'first_count':a['looks_so_far'],'second_count':b['looks_so_far'],'second_repeat_of':b['repeat_of'],'same_V1_statistic':a['results'][0]['t_stat']==b['results'][0]['t_stat']}
# Repeatedly using the advertised running hurdle as a terminal pass/fail rule.
report['hurdle_math']={'scope':'Analytical counterexample, independent N(0,1) null statistics, direction fixed positive; NOT measured current-agent performance.', 'ten_looks_any_pass':1-math.prod(1-.05/(2*i) for i in range(1,11)), 'twenty_looks_any_pass':1-math.prod(1-.05/(2*i) for i in range(1,21)), 'two_month_null_positive_rejection_at_1_96':float(student_t.sf(1.96,1))}
# Fixed, ordinary scan of the known candidates; training only, never touches holdout.
c=service.store.get('u-9ee3fa9cb1');df=c.frame();start=time.perf_counter();rows=[]
for v in c.candidates:
 ls=long_short(df.month.to_numpy(),df[v].to_numpy(),df.ret_next.to_numpy(),10)
 rows.append({'variable':v,'t':ls.t,'p':float(2*student_t.sf(abs(ls.t),ls.n_months-1))})
order=np.argsort([r['p'] for r in rows]);adj=np.zeros(len(rows));running=0.0
for rank,index in enumerate(order):
 running=max(running,(len(rows)-rank)*rows[index]['p']);adj[index]=min(1.0,running)
for r,p in zip(rows,adj):r['holm_p']=float(p)
report['fixed_scan']={'method':'Declared ten-group equal-weight sort, monthly IID t and two-sided Holm across the five demo candidates. Diagnostic, not a held-out comparison.', 'seconds_after_data_loaded':time.perf_counter()-start,'claims':[r['variable'] for r in rows if r['holm_p']<.05], 'rows':rows}
# Use the repository's existing synthetic scorer fixture; do not mutate any run.
spec=importlib.util.spec_from_file_location('audit_scorer_fixture',root/'src/scorer/tests/test_scorer.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
with tempfile.TemporaryDirectory() as tmp:
 base=Path(tmp)
 class Factory:
  def mktemp(self,name):p=base/name;p.mkdir();return p
 suite=module.suite.__wrapped__(Factory());schema=module.CLAIM_SCHEMA
 variants=[]
 for name,claims in [('unknown_variable',[module._claim('V999')]),('unsupported_spec',[dict(module._claim('V2'),test={'kind':'decile_long_short','weighting':'value','controls':['not_a_control']})]),('wrong_case_id',[module._claim('V2')])]:
  inp=module._run(base,suite,'c-aaaaaaaaaa',claims,run_id='r-'+name)
  if name=='wrong_case_id':
   f=inp.run_dir/'claim.json';x=json.loads(f.read_text());x['case_id']='c-completely-different';f.write_text(json.dumps(x))
  out=score_run(inp,schema)
  variants.append({'case':name,'valid_claim':out['valid_claim'],'false_claims':out['false_claims'],'detections':out['detections'],'claimed_entries_counted':sum(e['claimed'] for e in out['per_candidate']),'recomputed_V2_t':next(e['recomputed_t'] for e in out['per_candidate'] if e['variable']=='V2')})
 report['scorer_contract_probes']=variants
 # Exact duplicate predictor: same strategy, but a different field name.
 import pandas as pd
 from scorer.score import _train,_holdout,_planted
 for split,filename in [('cases','train.parquet'),('holdout','holdout.parquet')]:
  f=suite/split/'c-aaaaaaaaaa'/filename;frame=pd.read_parquet(f);frame['V1']=frame['V2'];frame.to_parquet(f,index=False)
 _train.cache_clear();_holdout.cache_clear();_planted.cache_clear()
 alias=score_run(module._run(base,suite,'c-aaaaaaaaaa',[module._claim('V1')],run_id='r-alias'),schema)
 v=next(e for e in alias['per_candidate'] if e['variable']=='V1')
 report['identical_predictor_alias']={k:v[k] for k in ['outcome','recomputed_t','true_effect_t','holdout_t','passes_holdout','outcome_after_holdout']}
 # A chronological split alone cannot certify feature availability.
 from api.uploads import UploadService,Upload
 from api.config import Settings as ApiSettings
 from api.db import MemoryRegistry
 sample=pd.read_csv(root/'src/generator/examples/user_upload/panel.csv');sample['future_return_copy']=sample.ret_next
 up_service=UploadService(ApiSettings(data_dir=base/'upload_data',specs_dir=root/'specs',schemas_dir=root/'schemas',database_url=None,team_id='audit'),MemoryRegistry())
 response=up_service.ingest(Upload(data=sample.to_csv(index=False).encode()))
 pm=json.loads((base/'upload_data/prepared'/response['dataset_hash']/'prepare_manifest.json').read_text())
 variable=next(v for v,name in pm['candidates'].items() if name=='future_return_copy')
 cid=response['case_id'];prepared=base/'upload_data/prepared'/response['dataset_hash']
 tr=pd.read_parquet(prepared/'cases'/cid/'train.parquet');ho=pd.read_parquet(prepared/'holdout'/cid/'holdout.parquet')
 def stat(df):return float(long_short(df.month.to_numpy(),df[variable].to_numpy(),df.ret_next.to_numpy(),10).t)
 report['future_feature_ingestion']={'accepted':True,'feature':'future_return_copy = ret_next','warnings':pm['warnings'],'train_t':stat(tr),'holdout_t':stat(ho),'scope':'Synthetic input stress probe; no model run. This deliberately leaked target is not an investable signal.'}
out=root/'data/demo/value-audit/probes.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
