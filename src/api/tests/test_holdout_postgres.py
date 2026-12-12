"""Adversarial integration tests use independent DB connections and file roots."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import json
import os
import shutil
import sys
import threading
import uuid

import pandas as pd
import psycopg
import pytest

from api.holdout import evaluate, status, summaries, migrate_legacy_receipts, receipt_path
from api.holdout_ledger import HoldoutLedger
from api.queue import QueueLauncher
from .test_holdout import fixture

URL = os.environ.get('TEST_DATABASE_URL')
pytestmark = pytest.mark.skipif(not URL, reason='TEST_DATABASE_URL not set')
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/test_interface'))
from test_interface.service import TestService as StatisticalService
from test_interface.cases import CaseStore
from test_interface.config import Settings as TISettings
from test_interface.log import PostgresLog


@pytest.fixture
def pg(tmp_path):
    s,rid,ds,h = fixture(tmp_path/'first')
    uid = uuid.uuid4().hex
    cid, panel = 'u-'+uid[:10], 'rp1:'+uid*2
    fp=json.loads((s.runs_dir/rid/'run.json').read_text())['dataset_fingerprint']
    prepared = s.prepared_dir/ds['dataset_hash']
    (prepared/'cases/u-test').rename(prepared/'cases'/cid)
    (prepared/'holdout/u-test').rename(prepared/'holdout'/cid)
    for p in s.data_dir.rglob('*.json'):
        p.write_text(p.read_text().replace('u-test',cid).replace('rp:one',panel).replace('fp:one',fp))
    h=prepared/'holdout'/cid/'holdout.parquet'
    ds={**ds,'case_id':cid}
    meta=json.loads((prepared/'cases'/cid/'case.json').read_text())
    meta.update(dataset_kind='user',dataset_fingerprint=fp,controls=[],train_months={'start':201901,'end':201912,'n':12})
    (prepared/'cases'/cid/'case.json').write_text(json.dumps(meta))
    (s.runs_dir/rid/'input/case.json').write_text(json.dumps(meta))
    s=replace(s,database_url=URL)
    counter='r-'+uid[:12]
    rp=s.runs_dir/rid/'run.json';run=json.loads(rp.read_text());run['test_interface_run_id']=counter;rp.write_text(json.dumps(run))
    service=StatisticalService(TISettings((s.prepared_dir,),s.schemas_dir,URL,s.team_id),CaseStore((s.prepared_dir,)),PostgresLog(URL))
    spec={'case_id':cid,'run_id':counter,'variables':['V1'],'direction':'positive','test':{'kind':'decile_long_short'}}
    assert service.run(spec).status_code==200
    return s,rid,ds,h,service,spec


def test_two_hosts_share_one_reservation_and_direct_service_cannot_bypass(pg,tmp_path,monkeypatch):
    s,rid,ds,h,service,spec=pg
    second=tmp_path/'second';shutil.copytree(s.data_dir,second);other=replace(s,data_dir=second)
    entered, release = threading.Event(), threading.Event()
    original=pd.read_parquet; reads=[]
    def gated(path,*args,**kwargs):
        if 'holdout' in str(path):
            reads.append(str(path));entered.set()
            assert release.wait(10)
        return original(path,*args,**kwargs)
    monkeypatch.setattr('api.holdout.pd.read_parquet',gated)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first=pool.submit(evaluate,s,rid)
        try:
            assert entered.wait(10)
            duplicate=pool.submit(evaluate,other,rid).result(timeout=5)
            assert duplicate['state']=='reserved'
            # Direct statistical service bypasses both UI and queue. Even a repeat is closed.
            for requested in [spec,{**spec,'run_id':'r-'+uuid.uuid4().hex[:12],'test':{'kind':'decile_long_short','n_groups':5}}]:
                response=service.run(requested)
                assert response.status_code==422 and 'closed' in response.body['errors'][0]
            assert service.family_status(duplicate['family_id'])['holdout_looks_used']==1
            assert service.family_status(duplicate['family_id'])['looks_so_far']==1
        finally:release.set()
        result=first.result(timeout=10)
    assert len(reads)==1 and result['state']=='completed'
    assert status(other,rid)==result
    assert not (s.data_dir/'validation').exists()  # DB authority, no local closure marker
    with pytest.raises(ValueError,match='closed'):QueueLauncher(other).start(ds,'attack-new-session')
    with psycopg.connect(URL,autocommit=True) as conn:
        assert conn.execute('select count(*) from holdout_looks where family_id=%s',(result['family_id'],)).fetchone()[0]==1
        for query in ['delete from holdout_looks where id=%s','update holdout_looks set result=null where id=%s',
                      'delete from holdout_results where holdout_id=%s','update holdout_results set result=result where holdout_id=%s']:
            with pytest.raises(psycopg.errors.InsufficientPrivilege):conn.execute(query,(result['reservation_id'],))


def test_completion_write_failure_withholds_statistics_and_never_recomputes(pg,monkeypatch):
    s,rid,ds,h,service,spec=pg
    def failed(*args):raise OSError('injected completion outage')
    monkeypatch.setattr(HoldoutLedger,'complete',failed)
    with pytest.raises(OSError):evaluate(s,rid)
    receipt=status(s,rid)
    assert receipt['state']=='reserved' and receipt['per_candidate']==[]
    assert summaries(s, [rid])[rid] == {'state': 'reserved'}
    h.unlink()
    assert evaluate(s,rid)==receipt
    assert service.run(spec).status_code==422


def test_database_outage_cannot_fall_back_to_local_files(pg,monkeypatch):
    s,rid,ds,h,service,spec=pg
    def failed(*args,**kwargs):raise psycopg.OperationalError('injected connection outage')
    monkeypatch.setattr('api.holdout_ledger.psycopg.connect',failed)
    def forbidden(*args):raise AssertionError('must not read reserved data')
    monkeypatch.setattr('api.holdout.pd.read_parquet',forbidden)
    with pytest.raises(psycopg.OperationalError):evaluate(s,rid)
    with pytest.raises(psycopg.OperationalError):QueueLauncher(s).start(ds,'outage')


def test_legacy_receipt_import_is_idempotent_and_closes_service(pg):
    s,rid,ds,h,service,spec=pg
    old=evaluate(replace(s,database_url=None),rid)
    migrate_legacy_receipts(s);migrate_legacy_receipts(s)
    saved=status(s,rid)
    assert saved['state']=='completed' and saved['per_candidate']==old['per_candidate']
    receipt_path(s,spec['case_id']).unlink(missing_ok=True)  # deleting disk cannot unlock DB
    shutil.rmtree(s.data_dir/'validation')
    assert evaluate(s,rid)==saved and service.run(spec).status_code==422


def test_wrong_database_counter_identity_refused_before_holdout(pg):
    s,rid,ds,h,service,spec=pg
    rp=s.runs_dir/rid/'run.json';run=json.loads(rp.read_text());run['test_interface_run_id']='r-nonexistent';rp.write_text(json.dumps(run))
    with pytest.raises(ValueError,match='statistical run'):evaluate(s,rid)
    assert HoldoutLedger(URL).get(run['family_id']) is None


def test_bulk_list_reads_authoritative_receipt_and_handles_missing_family(pg):
    s, rid, ds, h, service, spec = pg
    saved = evaluate(s, rid)
    assert HoldoutLedger(URL).get_many([saved['family_id'], 'absent-family']) == {saved['family_id']: saved}
    assert HoldoutLedger(URL).get_many([]) == {}
    h.unlink()
    assert summaries(s, [rid])[rid] == {'state': 'completed', 'passed': 1, 'checked': 1, 'inconclusive': 0}


def test_completed_record_cannot_change_the_frozen_policy(pg):
    s,rid,ds,h,service,spec=pg
    saved=evaluate(s,rid)
    for altered in [{'hurdle':0},{'months':[199001,209912,1000]},{'claim_hash':'fabricated'},
                    {'research_code_commit':'fabricated'},{'research_looks_at_open':0},{'opened_at':'fabricated'}]:
        with pytest.raises(ValueError,match='contract'):HoldoutLedger(URL).complete({**saved,**altered})


@pytest.mark.parametrize('attack',['returns','predictor','window','duplicate'])
def test_mutated_reserved_data_never_produces_validation(pg,attack):
    s,rid,ds,h,service,spec=pg
    df=pd.read_parquet(h)
    if attack=='returns':df['ret_next']=df.V1  # manufacture a seemingly perfect result
    elif attack=='predictor':df['V1']=df.ret_next
    elif attack=='window':df['month']=201901
    else:df=pd.concat([df,df.iloc[:1]],ignore_index=True)
    df.to_parquet(h)
    result=evaluate(s,rid)
    assert result['state']=='failed' and result['per_candidate']==[]
    assert status(s,rid)['state']=='failed'
    assert service.run(spec).status_code==422
