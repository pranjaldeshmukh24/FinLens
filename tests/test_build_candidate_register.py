import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import build_candidate_register as m

def sample(ticker='TCS',slot=None,value='10',unit=None,months=3):
    slot=slot or f'{ticker}-2025-26-Q4-QR'
    fy=slot.split('-')[1]+'-'+slot.split('-')[2]; q=slot.split('-')[3]; y=int(fy[:4]); end={'Q1':f'{y}-06-30','Q2':f'{y}-09-30','Q3':f'{y}-12-31','Q4':f'{y+1}-03-31'}[q]
    return dict(ticker=ticker,slot_id=slot,source_sha256='a'*64,source_path=str(m.source_path(ticker,slot)),basis='consolidated',metric='profit_for_period',value=value,unit=unit,unit_candidate='INR crore',operations_scope='as_reported_unspecified',period_end=end,duration_months=months,fy=fy,period='FY' if months==12 else q,status='candidate_pending_review',approved_for_ingestion=False)

def hul(f):
    f=dict(f);f['candidate_id']=m.obj_hash(f); key={k:f[k] for k in ('ticker','basis','period_end','duration_months','operations_scope','unit')};key.update(statement_type='income_statement',metric_identity=f['metric'],period_kind='duration',measurement_role='reported_value')
    return dict(source=f,observation_id=f['candidate_id'],group_id=m.obj_hash(key),group_key=key,status='candidate_pending_review',approved_for_ingestion=False,normalized_value=f['value'],canonical_metric=f['metric'],unit_evidence_method='explicit_workbook_header',scope_status='in_scope',review_flags=[])

def test_unknown_unit_not_promoted():
    o=m.convert('TCS',sample(),'v');assert o['normalized_value'] is None and o['candidate_value']=='10' and not o['approved_for_ingestion']

def test_period_duration_distinct():
    a=m.convert('TCS',sample(),'v');b=m.convert('TCS',sample(months=12),'v');assert a['group_id']!=b['group_id']

def test_scope_and_basis_separate():
    a=sample();b=dict(a,basis='standalone');c=dict(a,operations_scope='continuing_operations');assert len({m.convert('TCS',f,'v')['group_id'] for f in (a,b,c)})==3

def test_hul_precision_only_classification():
    a=sample('HINDUNILVR',unit='INR crore',value='8151');b=dict(a,value='8151.000000000001');c=dict(a,value='8151.15')
    obs=[m.convert('HINDUNILVR',hul(f),'v') for f in (a,b,c)]
    g=m.group_candidates(obs[:2])[0];assert g['status']=='precision_artifact_candidate' and len(g['values'])==2 and not g['approved_for_ingestion']
    assert m.group_candidates(obs)[0]['status']=='conflicting_values'

def test_no_tolerance_for_non_hul():
    a=sample('RELIANCE',unit='INR crore');b=dict(a,value='10.000000000001');assert m.group_candidates([m.convert('RELIANCE',f,'v') for f in (a,b)])[0]['status']=='conflicting_values'

def test_bad_metadata_or_candidate_id_fails():
    for f in (dict(sample(),period='Q3'),dict(sample(),candidate_id='invalid'),dict(sample(),approved_for_ingestion=True)):
        with pytest.raises(ValueError):m.convert('TCS',f,'v')

def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj))

def fixture(root):
    base=root/'data/processed/extraction'
    for ticker,(folder,version) in m.INPUTS.items():
        rows=[];is_hul=ticker=='HINDUNILVR'
        for slot in sorted(m.expected_slots(ticker)):
            f=sample(ticker,slot,unit=None if ticker=='TCS' else 'INR crore');p=root/f['source_path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_text(slot);f['source_sha256']=m.file_hash(p);rows.append(hul(f) if is_hul else f)
        summary=dict(version=version,verified_facts=0,cloud_ingestion_allowed=False)
        if is_hul:
            summary.update(observations=len(rows),input_hashes={})
            for i,name in enumerate(('hul_structured_v1','hul_other_v2')):
                p=base/name/'candidate_facts.json';write(p,[r['source'] for r in rows[i*6:(i+1)*6]]);summary['input_hashes'][name]=m.file_hash(p)
        else:summary.update(documents=12,status={'candidate_extracted':12},candidate_facts=len(rows))
        write(base/folder/'summary.json',summary);write(base/folder/('normalized_candidates.json' if is_hul else 'candidate_facts.json'),rows)

def test_five_company_integration(tmp_path):
    fixture(tmp_path);s=m.run(tmp_path);assert s['observations']==60 and s['groups']==60 and s['source_files_hash_checked']==60 and s['unconfirmed_currency_observations']==12 and s['verified_facts']==0

def test_changed_source_fails_closed(tmp_path):
    fixture(tmp_path);(tmp_path/m.source_path('MARUTI','MARUTI-2025-26-Q4-QR')).write_text('changed')
    with pytest.raises(ValueError,match='Source changed'):m.run(tmp_path)
    assert not (tmp_path/'data/processed/extraction/unified_candidates_v1').exists()
