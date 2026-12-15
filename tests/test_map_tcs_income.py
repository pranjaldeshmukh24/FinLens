import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from map_tcs_income import parse_page,make_candidates

def lines(*s):return [dict(text=t,x0=0,top=i*10,x1=100,bottom=i*10+8) for i,t in enumerate(s)]
def example(unit='(₹ crore)',dates='March 31, December 31, March 31, March 31, March 31,',groups='Three months ended Year ended', revenue='Revenue from operations 100 90 80 350 300'):
    return lines('TATA CONSULTANCY SERVICES LIMITED','Audited Consolidated Statement of Financial Results',unit,groups,dates,'2026 2025 2025 2026 2025',revenue,'Other income 5 5 5 10 10','TOTAL INCOME 105 95 85 360 310','TOTAL EXPENSES 70 60 50 240 200','PROFIT BEFORE TAX 35 35 35 120 110','TOTAL TAX EXPENSE 5 5 5 20 20','PROFIT FOR THE YEAR 30 30 30 100 90','OTHER COMPREHENSIVE INCOME (OCI)')
def test_q4_duration_and_checks():
    t=parse_page(example(),'2025-26',4)
    assert [c['duration_months'] for c in t['columns']]==[3,3,3,12,12]
    assert len(t['arithmetic_checks'])==10 and all(c['status']=='exact' for c in t['arithmetic_checks'])
def test_missing_currency_not_promoted():
    t=parse_page(example(unit='( crore)'),'2025-26',4)
    r=make_candidates('TCS-test',Path('test.pdf'),'abc',1,t)
    assert all(x['unit'] is None and not x['approved_for_ingestion'] for x in r)
def test_date_reorder_rejected():
    with pytest.raises(ValueError):parse_page(example(dates='December 31, March 31, March 31, March 31, March 31,'),'2025-26',4)
def test_missing_groups_rejected():
    with pytest.raises(ValueError):parse_page(example(groups='Three months ended'),'2025-26',4)
def test_malformed_core_rejected():
    with pytest.raises(ValueError):parse_page(example(revenue='Revenue from operations 10S 90 80 350 300'),'2025-26',4)
def test_nonconsolidated_ignored():
    x=example();x[1]['text']='Audited Standalone Statement of Financial Results';assert parse_page(x,'2025-26',4) is None
def test_arithmetic_mismatch_flagged():
    t=parse_page(example(revenue='Revenue from operations 101 90 80 350 300'),'2025-26',4)
    assert any(c['status']=='review' for c in t['arithmetic_checks'])
    r=make_candidates('TCS-test',Path('test.pdf'),'abc',1,t)
    assert any('arithmetic_mismatch_review' in x['flags'] for x in r)
