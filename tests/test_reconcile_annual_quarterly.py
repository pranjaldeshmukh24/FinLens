import sys
from pathlib import Path
from copy import deepcopy
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from reconcile_annual_quarterly import compare_row, quarter_dates, digest, number

def fixture(t='TCS',metric='revenue_from_operations',fy='2024-25'):
    a=dict(ticker=t,metric=metric,financial_year=fy,basis='consolidated',duration_months=12,period_kind='duration',normalized_unit='INR crore',period_end=quarter_dates(fy)[-1],normalized_value='100',observation_id='annual',source_path='annual.pdf',pdf_page=1,operations_scope='as_reported_scope_review_pending')
    q=[dict(ticker=t,metric=metric,period_end=d,basis='consolidated',duration_months=3,unit='INR crore',approved_for_ingestion=False,value='25',operations_scope='as_reported_unspecified',reconciled_id=str(i),slot_id=str(i),source_path='q.pdf',source_sha256='hash',locator={},metric_mapping_status='exact_target_source_match') for i,d in enumerate(quarter_dates(fy))]
    return a,q

def test_match_no_approval():
    a,q=fixture(); r=compare_row(a,q,[]); assert r['status']=='original_numeric_agreement' and not r['calculation_allowed'] and not r['approved_for_ingestion']
def test_difference():
    a,q=fixture(); a['normalized_value']='100.1'; assert compare_row(a,q,[])['original_delta_crore']=='0.1'
def test_missing_quarter():
    a,q=fixture();
    with pytest.raises(ValueError): compare_row(a,q[:3],[])
def test_duplicate_quarter():
    a,q=fixture();
    with pytest.raises(ValueError): compare_row(a,q+[q[0]],[])
def test_unit_mismatch():
    a,q=fixture(); q[0]['unit']='INR million'
    with pytest.raises(ValueError): compare_row(a,q,[])
def test_hul_metric_mismatch():
    a,q=fixture('HINDUNILVR');
    for r in q:r['metric']='sale_of_products'
    r=compare_row(a,q,[]); assert r['status']=='metric_definition_mismatch' and r['original_sum_crore'] is None

def test_scope_mismatch():
    a,q=fixture('HINDUNILVR','total_income'); a['operations_scope']='continuing_operations'; assert compare_row(a,q,[])['status']=='reporting_scope_mismatch'
def test_revised_values():
    a,q=fixture('MARUTI',fy='2023-24'); a['normalized_value']='102.1'
    rev=[dict(original_record_id=r['reconciled_id'],metric=r['metric'],original_slot=r['slot_id'],period_end=r['period_end'],basis=r['basis'],duration_months=3,original_sha256='hash',original_crore='25',comparative_crore='26',original_million='250',comparative_million='260',delta_crore='1',approved_for_ingestion=False,calculation_allowed=False) for r in q[:2]]
    result=compare_row(a,q,rev); assert result['original_delta_crore']=='2.1' and result['version_adjusted_delta_crore']=='0.1' and result['status']=='unresolved_numeric_difference'; assert q[0]['value']=='25'
    a['normalized_value']='102'; assert compare_row(a,q,rev)['status']=='version_adjusted_agreement'
    rev[0]['delta_crore']='2'
    with pytest.raises(ValueError): compare_row(a,q,rev)
def test_digest_stable_and_nonfinite():
    assert digest({'a':1,'b':2})==digest({'b':2,'a':1})
    with pytest.raises(ValueError): number('NaN')
