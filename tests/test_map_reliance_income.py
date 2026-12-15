import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from map_reliance_income import expected_columns, strict_value, parse_page, make_candidates

def lines(*texts):
    return [dict(text=t,x0=40,top=i*10,x1=500,bottom=i*10+8) for i,t in enumerate(texts)]

def sample():
    return lines('Reliance Industries Limited','UNAUDITED CONSOLIDATED FINANCIAL RESULTS FOR THE QUARTER ENDED 30TH JUNE, 2025',
        '(INR in crore, except per share data and ratios)','Quarter Ended','Year Ended','Particulars',
        "30th Jun'25 31st Mar'25 30th Jun'24 31st Mar'25",'Income',
        'Value of Sales & Services (Revenue) 110 110 90 400','Less: GST Recovered 10 10 10 40',
        'Revenue from Operations 100 100 80 360','Other Income 5 5 5 20','Total Income 105 105 85 380',
        'Total Expenses 80 80 60 290','Profit Before Tax 25 25 25 90','Other Comprehensive Income')

def test_quarter_and_annual_same_date_distinct():
    cols=expected_columns('2025-26',1)
    assert cols[1]['period_end']==cols[3]['period_end']=='2025-03-31'
    assert [cols[i]['duration_months'] for i in [1,3]]==[3,12]
    assert cols[0]['fy']=='2025-26'

def test_q4_and_ytd():
    c=expected_columns('2024-25',4)
    assert c[0]['period_end']=='2025-03-31' and c[1]['period_end']=='2024-12-31'
    assert c[3]['duration_months']==12
    assert [x['duration_months'] for x in expected_columns('2024-25',2)]==[3,3,3,6,6,12]

def test_strict_numeric():
    assert strict_value('(1,234.50)')=='-1234.50'
    assert strict_value('2,55,324')=='255324'
    assert all(strict_value(s) is None for s in ('-','2S,889','323,385]','12,34','1 234'))

def test_map_candidates_and_checks():
    table=parse_page(sample(),'2025-26',1)
    assert table['rows']['revenue_from_operations']['values'][0]=='100'
    assert len(table['arithmetic_checks'])==8
    assert all(c['status']=='exact' for c in table['arithmetic_checks'])
    facts=make_candidates('RELIANCE-2025-26-Q1-QR','data/raw/test.pdf','a'*64,1,table)
    assert len(facts)==28 and all(f['approved_for_ingestion'] is False for f in facts)
    assert len({f['candidate_id'] for f in facts})==len(facts)

def test_wrong_filing_and_missing_unit_rejected():
    with pytest.raises(ValueError,match='current period'): parse_page(sample(),'2024-25',1)
    rows=sample();rows[2]['text']='(amounts)'
    with pytest.raises(ValueError,match='crore'):parse_page(rows,'2025-26',1)

def test_missing_or_reordered_date_columns_rejected():
    rows=sample();rows[6]['text']="30th Jun'24 31st Mar'25 30th Jun'25 31st Mar'25"
    with pytest.raises(ValueError,match='Date columns'):parse_page(rows,'2025-26',1)

def test_invalid_required_value_and_duplicate_rejected():
    rows=sample(); rows[10]['text']='Revenue from Operations 100 10S 80 360'
    with pytest.raises(ValueError,match='Missing required'):parse_page(rows,'2025-26',1)
    rows=sample();rows.insert(11,dict(rows[10]))
    with pytest.raises(ValueError,match='Duplicate'):parse_page(rows,'2025-26',1)

def test_arithmetic_mismatch_flagged():
    rows=sample();rows[12]['text']='Total Income 106 105 85 380'
    t=parse_page(rows,'2025-26',1)
    assert any(c['status']=='review' for c in t['arithmetic_checks'])
    facts=make_candidates('slot','test.pdf','b'*64,1,t)
    assert all('arithmetic_mismatch_review' in f['flags'] for f in facts if f['column_index']==1)
