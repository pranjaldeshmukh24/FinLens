import hashlib
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import prepare_mvp_evidence as m


def fixture():
    common=dict(ticker='TCS',slot_id='synthetic',source_path='source.pdf',source_sha256='0'*64,basis='consolidated',approved_for_ingestion=False,calculation_allowed=False,period_end='2026-03-31',duration_months=3,metric='total_income',operations_scope='as_reported_unspecified',reporting_version='original')
    q=[dict(common,reconciled_id=f'q{i}',value='100',unit='INR crore',metric_mapping_status='exact_target_source_match',locator={'format':'pdf','pdf_page':1},source_review={'observation_id':f'o{i}'},cross_period_calculation_allowed=False,cross_company_comparison_allowed=False) for i in range(180)]
    a=[dict(common,observation_id=f'a{i}',normalized_value='400',normalized_unit='INR crore',pdf_page=1,source_column_number=1,duration_months=12) for i in range(105)]
    n=[dict(common,passage_id=f'n{i}',financial_year='2025-26',topic='Example',category='business_overview',pdf_page=1,status='source_reviewed_local_candidate') for i in range(11)]
    return dict(quarterly=q,annual=a,narrative=n,annual_review=[{'status':'original_numeric_agreement'} for _ in range(45)],versions=[{'numeric_status':'exact_agreement'} for _ in range(70)],maruti=[{'original_record_id':f'q{i}'} for i in range(6)],conflicts=[{'scope_status':'out_of_scope'} for _ in range(34)])

def test_proposal_preserves_counts_and_no_approval():
    rows=m.proposal(fixture()); assert len(rows)==296
    assert all(not r['approved_for_local_retrieval'] and not r['approved_for_ingestion'] and not r['calculation_allowed'] and not r['cloud_ingestion_allowed'] for r in rows)
    assert m.summarize(rows)['statuses']=={'eligible_for_local_approval_review':290,'held_pending_resolution':6}

def test_alias_version_and_reconciliation_holds():
    d=fixture(); d['quarterly'][7]['metric_mapping_status']='provisional_filing_specific_alias'; d['versions'][0]={'numeric_status':'different','original_observation_id':'a0'}
    d['annual_review'][0]={'status':'unresolved_numeric_difference','annual_observation_id':'a1','quarters':[{'reconciled_id':'q8'}]}
    r={x['evidence_id']:x for x in m.proposal(d)}
    assert r['q7']['hold_reasons']==['provisional_metric_alias']; assert r['a0']['hold_reasons']==['annual_reporting_version_difference']; assert r['q8']['hold_reasons']==r['a1']['hold_reasons']==['unresolved_numeric_difference']

def test_conflict_id_held():
    d=fixture(); d['conflicts'][0]={'scope_status':'in_scope','observation_ids':['o20']}; assert m.proposal(d)[20]['hold_reasons']==['unresolved_candidate_conflict']

def test_duplicate_id_rejected():
    d=fixture(); d['quarterly'][0]['reconciled_id']='q1'
    with pytest.raises(ValueError,match='Duplicate'): m.proposal(d)

def test_prior_approval_rejected():
    d=fixture(); d['annual'][0]['approved_for_ingestion']=True
    with pytest.raises(ValueError,match='approval'): m.proposal(d)

def test_invalid_value_rejected():
    d=fixture(); d['quarterly'][0]['value']='NaN'
    with pytest.raises(ValueError,match='Invalid financial'): m.proposal(d)

def test_narrative_hash_rejects_changed_text():
    s='Synthetic text'; r={'text':s,'characters':len(s),'passage_sha256':hashlib.sha256(s.encode()).hexdigest()}; assert m.content_digest([r],'narrative')==m.digest([{k:v for k,v in r.items() if k!='text'}]); r['text']='Synthetic test'
    with pytest.raises(ValueError,match='text hash'): m.content_digest([r],'narrative')

def test_source_hash_check(tmp_path):
    p=tmp_path/'source.pdf'; p.write_bytes(b'fixture'); row={'source_path':'source.pdf','source_sha256':hashlib.sha256(b'fixture').hexdigest()}; assert m.verify_sources(tmp_path,[row,row])==1; p.write_bytes(b'changed')
    with pytest.raises(ValueError,match='Source changed'): m.verify_sources(tmp_path,[row])

def test_metric_definition_mismatch_does_not_merge():
    d=fixture(); d['annual_review'][0]={'status':'metric_definition_mismatch'}; rows=m.proposal(d); assert all(r['allowed_mode']=='exact_as_reported_lookup_only' for r in rows if r['evidence_type']!='narrative')
