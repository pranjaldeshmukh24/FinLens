import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from compare_core_source_review import compare

def sample():
    a=dict(ticker='TCS',slot_id='TCS-2025-26-Q4-QR',metric='profit_for_period',review_id='r',observation_id='o',source_path='data/raw/TCS/2025-26/quarterly_results/TCS-2025-26-Q4-QR.pdf',source_sha256='a'*64,period_end='2026-03-31',locator={'pdf_page':9,'column_number':1})
    b=dict(review_id='r',observation_id='o',source_sha256='a'*64,candidate_value='13784',normalized_value=None,unit_candidate='INR crore')
    r={k:v for k,v in a.items() if k not in ('locator','observation_id')};r.update(pdf_page=9,column_number=1,basis='consolidated',duration_months=3,unit='INR crore',source_value='13784',semantic_status='exact_target')
    return a,b,r

def test_match_pending_unit():
    a,b,r=sample(); out=compare([a],[b],[],[r])[0];assert out['status']=='numeric_match_unit_visually_corroborated' and not out['approved_for_ingestion']

def test_confirmed_unit():
    a,b,r=sample();b['normalized_value']='13784';assert compare([a],[b],[],[r])[0]['status']=='exact_numeric_unit_match'

def test_wrong_number():
    a,b,r=sample();b['candidate_value']='13785';assert compare([a],[b],[],[r])[0]['status']=='numeric_mismatch'

def test_wrong_unit():
    a,b,r=sample();b['unit_candidate']='INR lakh';assert compare([a],[b],[],[r])[0]['status']=='unit_mismatch'

def test_changed_source():
    a,b,r=sample();r['source_sha256']='b'*64
    with pytest.raises(ValueError,match='Source identity mismatch'):compare([a],[b],[],[r])

def test_gap_is_not_approval():
    a,b,r=sample();r['review_id']=None;assert compare([],[],[a],[r])[0]['status']=='source_reading_only_missing_candidate';r['semantic_status']='proposed_equivalence_pending';assert compare([],[],[a],[r])[0]['status']=='metric_definition_review'

def test_bad_column():
    a,b,r=sample();r['column_number']=2
    with pytest.raises(ValueError,match='Reference source mismatch'):compare([a],[b],[],[r])

def test_duplicate_reference():
    a,b,r=sample()
    with pytest.raises(ValueError,match='Duplicate source reading'):compare([a],[b],[],[r,r])
