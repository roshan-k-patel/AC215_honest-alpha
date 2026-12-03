from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from api.app import create_app
from api.db import MemoryRegistry
from api.holdout import evaluate, status, HoldoutError
from api.queue import QueueLauncher
from .test_workspace import settings


def fixture(tmp_path):
    s = replace(settings(tmp_path), holdout_enabled=True)
    dh = 'a'*64
    p = s.prepared_dir/dh
    c = p/'cases/u-test'; c.mkdir(parents=True)
    meta = {'case_id':'u-test','return_panel_id':'rp:one','candidates':[{'variable':'V1'}],'train_months':{'start':201901,'end':201912,'n':12}}
    (c/'case.json').write_text(json.dumps(meta)); (c/'brief.md').write_text('test')
    (p/'prepare_manifest.json').write_text(json.dumps({'return_panel_id':'rp:one','dataset_fingerprint':'fp:one','split':{'holdout':[202001,202012,12]}}))
    h=p/'holdout/u-test';h.mkdir(parents=True)
    rng=np.random.default_rng(7);x=rng.normal(size=1200)
    df=pd.DataFrame({'permno':np.tile(np.arange(100),12),'month':np.repeat(np.arange(202001,202013),100),'V1':x,'ret_next':x*.01+rng.normal(0,.03,1200)})
    df.to_parquet(h/'holdout.parquet')
    train=df.copy();train.month-=100;train.to_parquet(c/'train.parquet')
    ds={'dataset_hash':dh,'case_id':'u-test'}
    rid=QueueLauncher(s).start(ds,'first')['run_id'];d=s.runs_dir/rid
    run={'status':'done','case_id':'u-test','claim_valid':True,'dataset_fingerprint':'fp:one','family_id':'rp:one|'+s.team_id}
    (d/'run.json').write_text(json.dumps(run))
    launch=json.loads((d/'launch.json').read_text());launch['state']='finished';(d/'launch.json').write_text(json.dumps(launch))
    (d/'claim.json').write_text(json.dumps({'case_id':'u-test','claims':[{'variable':'V1','direction':'positive','test':{'kind':'decile_long_short'}}]}))
    refresh_fingerprint(s,rid,ds,h/'holdout.parquet')
    return s,rid,ds,h/'holdout.parquet'


def refresh_fingerprint(s,rid,ds,h):
    from generator.fingerprint import dataset_fingerprint
    train=s.prepared_dir/ds['dataset_hash']/'cases'/ds['case_id']/'train.parquet'
    fp=dataset_fingerprint(pd.concat([pd.read_parquet(train),pd.read_parquet(h)],ignore_index=True),sort_by=['permno','month'])
    paths=[s.runs_dir/rid/'run.json', s.runs_dir/rid/'input/case.json',
           s.prepared_dir/ds['dataset_hash']/'prepare_manifest.json',train.parent/'case.json']
    for path in paths:
        value=json.loads(path.read_text());value['dataset_fingerprint']=fp;path.write_text(json.dumps(value))


def test_concurrent_once_and_restart_and_queue_closure(tmp_path):
    s,rid,ds,h=fixture(tmp_path)
    original=(s.runs_dir/rid/'claim.json').read_bytes()
    with ThreadPoolExecutor(max_workers=4) as pool:
        receipts=list(pool.map(lambda _:evaluate(s,rid),range(4)))
    assert all(r==receipts[0] for r in receipts)
    assert receipts[0]['state']=='completed' and receipts[0]['per_candidate'][0]['passes_holdout']
    h.unlink()  # repeated calls must not touch holdout again
    assert evaluate(s,rid)==receipts[0]
    assert (s.runs_dir/rid/'claim.json').read_bytes()==original
    with pytest.raises(ValueError,match='closed'):
        QueueLauncher(s).start(ds,'second')
    assert status(s,rid)==receipts[0]


def test_failure_consumes_reservation_and_withholds_results(tmp_path):
    s,rid,ds,h=fixture(tmp_path);h.write_bytes(b'not parquet')
    r=evaluate(s,rid)
    assert r['state']=='failed' and r['per_candidate']==[]
    assert evaluate(s,rid)==r
    with pytest.raises(ValueError,match='closed'):QueueLauncher(s).start(ds,'second')


def test_running_family_refused_and_changed_snapshot_rejected(tmp_path):
    s,rid,ds,h=fixture(tmp_path)
    second=QueueLauncher(s).start(ds,'second')['run_id']
    with pytest.raises(HoldoutError,match='active'):evaluate(s,rid)
    lp=s.runs_dir/second/'launch.json';v=json.loads(lp.read_text());v['state']='finished';lp.write_text(json.dumps(v))
    evaluate(s,rid)
    cp=s.runs_dir/rid/'claim.json';c=json.loads(cp.read_text());c['claims'][0]['direction']='negative';cp.write_text(json.dumps(c))
    with pytest.raises(HoldoutError,match='snapshot'):evaluate(s,rid)


def test_api_export_and_disabled_mode(tmp_path):
    s,rid,ds,h=fixture(tmp_path)
    client=TestClient(create_app(s,registry=MemoryRegistry()))
    assert client.get(f'/runs/{rid}/holdout').json()['state']=='available'
    assert client.post(f'/runs/{rid}/holdout').json()['state']=='completed'
    assert client.get(f'/runs/{rid}/export').json()['holdout_validation']['state']=='completed'
    client=TestClient(create_app(replace(s,holdout_enabled=False),registry=MemoryRegistry()))
    assert client.post(f'/runs/{rid}/holdout').status_code==409


@pytest.mark.parametrize('change',['invalid','empty','identity','unsupported'])
def test_bad_claim_never_opens_holdout(tmp_path,change):
    s,rid,ds,h=fixture(tmp_path);p=s.runs_dir/rid/'claim.json';c=json.loads(p.read_text())
    if change=='invalid':c['claims'][0]['variable']='V99'
    if change=='empty':c['claims']=[]
    if change=='identity':c['case_id']='u-other'
    if change=='unsupported':c['claims'][0]['test']['weighting']='value'
    p.write_text(json.dumps(c))
    with pytest.raises(ValueError):evaluate(s,rid)
    assert not list((s.data_dir/'validation').glob('*.json'))


def test_reservation_failure_never_reads_reserved_rows(tmp_path,monkeypatch):
    s,rid,ds,h=fixture(tmp_path)
    def fail(*args):raise OSError('disk full')
    monkeypatch.setattr('api.holdout.write_json',fail)
    def forbidden(*args):raise AssertionError('read before durable reservation')
    monkeypatch.setattr('api.holdout.pd.read_parquet',forbidden)
    with pytest.raises(OSError,match='disk full'):evaluate(s,rid)


def test_reupload_same_family_cannot_reopen(tmp_path):
    import shutil
    s,rid,ds,h=fixture(tmp_path);evaluate(s,rid)
    new={**ds,'dataset_hash':'b'*64}
    shutil.copytree(s.prepared_dir/ds['dataset_hash'],s.prepared_dir/new['dataset_hash'])
    with pytest.raises(ValueError,match='closed'):QueueLauncher(s).start(new,'new-upload')


def test_negative_direction_and_multiple_claim_hurdle(tmp_path):
    s,rid,ds,h=fixture(tmp_path)
    d=s.runs_dir/rid
    meta=json.loads((d/'input/case.json').read_text());meta['candidates'].append({'variable':'V2'})
    (d/'input/case.json').write_text(json.dumps(meta))
    df=pd.read_parquet(h);df['V2']=-df.V1;df.to_parquet(h)
    claim=json.loads((d/'claim.json').read_text());claim['claims'].append({'variable':'V2','direction':'negative','test':{'kind':'decile_long_short'}})
    (d/'claim.json').write_text(json.dumps(claim))
    tp=s.prepared_dir/ds['dataset_hash']/'cases/u-test/train.parquet'
    train=pd.read_parquet(tp);train['V2']=-train.V1;train.to_parquet(tp)
    refresh_fingerprint(s,rid,ds,h)
    result=evaluate(s,rid)
    assert result['hurdle']>1.95
    assert result['per_candidate'][1]['holdout_t']<0 and result['per_candidate'][1]['passes_holdout']
