import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import build_candidate_register as b
import prepare_financial_validation as m

def sample(t='TCS',metric='revenue_from_operations',slot='TCS-2025-26-Q4-QR',end='2026-03-31',basis='consolidated',value='1234567',unit=None,months=3):
    fy,q=b.fiscal(end,months,'duration')
    f={'ticker':t,'slot_id':slot,'source_sha256':'a'*64,'source_path':str(b.source_path(t,slot)),'basis':basis,'metric':metric,'value':value,'unit':unit,'unit_candidate':'INR crore','operations_scope':'as_reported_unspecified','period_end':end,'duration_months':months,'fy':fy,'period':q,'status':'candidate_pending_review','approved_for_ingestion':False,'pdf_page':9,'column_index':1,'raw_label':'Revenue from operations','raw_line':'Revenue from operations '+value,'raw_token':value}
    return b.convert(t,f,'v')

def queue(*rows): return m.build_queue(rows,b.group_candidates(rows))

def test_original_quarter_selected_and_blind():
    a=sample(); q,e,g=queue(a)
    assert len(q)==1 and len(e)==1 and len(g)==179
    assert '1234567' not in str(q) and '1234567'==e[0]['candidate_value']
    assert q[0]['locator']['pdf_page']==9 and e[0]['normalized_value'] is None
    assert 'currency_unit_unconfirmed' in q[0]['review_flags']

def test_comparative_not_substituted():
    q,e,g=queue(sample(end='2025-03-31'))
    assert not q and len(g)==180

def test_annual_and_standalone_excluded():
    q,e,g=queue(sample(months=12),sample(basis='standalone'))
    assert not q and len(g)==180

def test_duplicate_target_quarantined():
    q,e,g=queue(sample(),sample(value='456'))
    assert not q and sum(x['status']=='ambiguous_candidates' for x in g)==1

def test_bank_income_not_aliased_to_revenue():
    q,e,g=queue(sample(t='HDFCBANK',slot='HDFCBANK-2025-26-Q4-QR',metric='interest_earned',unit='INR crore'))
    assert q[0]['metric']=='interest_earned'

def test_invalid_locator_rejected():
    a=sample();a['source'].pop('pdf_page')
    with pytest.raises(ValueError,match='Missing PDF page'):queue(a)

def test_conflict_flag_preserved():
    a=sample(slot='TCS-2024-25-Q4-QR',end='2025-03-31'); c=sample(end='2025-03-31',value='999')
    q,e,g=queue(a,c)
    assert len(q)==1 and q[0]['group_status']=='conflicting_values'

def test_excel_locator():
    assert m.source_locator({'sheet':'SEBI Consolidated','value_cell':'C19','label_cell':'E19'})['value_cell']=='C19'
