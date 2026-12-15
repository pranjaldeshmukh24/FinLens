import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from review_comparability import assess, conflict_queue, digest, verify
import pytest

def row(t='TCS',p='2023-06-30',m='total_income',scope='as_reported_unspecified',**kw):
    r=dict(ticker=t,period_end=p,metric=m,operations_scope=scope,unit='INR crore',basis='consolidated',duration_months=3,reporting_version='original_quarter_filing',value='100',metric_mapping_status='exact_target_source_match',reconciled_id=t+p+m,slot_id=t+p,source_review={})
    r.update(kw);return r

def test_ordinary_qoq_needs_review():
    d=assess(row(),row(p='2023-09-30'),'qoq');assert d['decision']=='review_required' and not d['execution_allowed']

def test_hdfc_merger_boundary():
    d=assess(row('HDFCBANK'),row('HDFCBANK','2024-06-30'),'yoy');assert 'hdfc_pre_post_merger_boundary' in d['hard_reasons'] and d['decision']=='blocked'

def test_hul_scope_boundary():
    d=assess(row('HINDUNILVR',p='2025-09-30'),row('HINDUNILVR',p='2025-12-31',scope='continuing_operations'),'qoq');assert 'continuing_vs_non_equivalent_scope' in d['hard_reasons']

def test_bank_income_comparison_blocked():
    assert 'banking_vs_nonbank_definition' in assess(row('HDFCBANK'),row(),'cross_company')['hard_reasons']

def test_different_metric_and_period_rejected():
    d=assess(row(),row(p='2024-06-30',m='profit_for_period'),'qoq');assert {'different_metric_definitions','wrong_period_interval'}<=set(d['hard_reasons'])

def test_maruti_version_review():
    d=assess(row('MARUTI'),row('MARUTI','2023-09-30'),'qoq');assert 'maruti_comparative_version_review' in d['review_reasons'] and not d['execution_allowed']

def test_reliance_bridge_not_approval():
    a=row('RELIANCE',m='profit_for_period');b=row('RELIANCE','2024-06-30','profit_for_period',metric_mapping_status='provisional_filing_specific_alias');d=assess(a,b,'yoy',{(a['slot_id'],b['slot_id'])});assert d['supporting_evidence'] and 'provisional_metric_alias' in d['review_reasons'] and not d['execution_allowed']

def test_nonpositive_base_blocked():
    assert 'nonpositive_growth_base' in assess(row(value='0'),row(p='2023-09-30'),'qoq')['hard_reasons']

def test_precision_no_mutation_and_limit():
    c={'key':{'unit':'INR crore','statement_type':'income_statement'},'values':['100','100.000000000001'],'scope_status':'in_scope','status':'precision_artifact_candidate'};d=conflict_queue([c])[0];assert d['route']=='precision_review' and not d['resolved'] and d['original_group']==c
    with pytest.raises(ValueError):conflict_queue([dict(c,values=['100','100.1'])])

def test_digest_and_missing_targets():
    assert digest({'a':1,'b':2})==digest({'b':2,'a':1})
    with pytest.raises(ValueError):verify([],[],[])
