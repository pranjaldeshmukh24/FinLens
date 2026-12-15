from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from map_tcs_income_v2 import parse_page, make_candidates
from test_map_tcs_income import example

def test_interim_header():
    x=example();x[1]['text']='Audited Consolidated Interim Statement of Financial Results'
    assert parse_page(x,'2025-26',4)
def test_older_period_phrase():
    assert parse_page(example(groups='Three month period ended Year ended'),'2025-26',4)
@pytest.mark.parametrize('unit',["I' crore)","~ crore)","(' crore)",'(" crore)'])
def test_glyph_variants_never_approved(unit):
    t=parse_page(example(unit=unit),'2025-26',4)
    assert all(r['unit'] is None and not r['approved_for_ingestion'] for r in make_candidates('x',Path('x.pdf'),'sha',1,t))
def test_malformed_total_retains_only_other_candidates():
    x=example();x[8]['text']='TOTAL INCOME 10S 95 85 360 310';t=parse_page(x,'2025-26',4)
    assert 'total_income' not in t['rows'] and t['rejected_rows']
    assert all('table_has_rejected_rows' in r['flags'] for r in make_candidates('x',Path('x.pdf'),'sha',1,t))
def test_ambiguous_revenue_still_rejected():
    with pytest.raises(ValueError):parse_page(example(revenue='Revenue from operations 10S 90 80 350 300'),'2025-26',4)
def test_wrong_currency_rejected():
    with pytest.raises(ValueError):parse_page(example(unit='(USD crore)'),'2025-26',4)
def test_wrong_order_rejected():
    with pytest.raises(ValueError):parse_page(example(dates='December 31, March 31, March 31, March 31, March 31,'),'2025-26',4)
