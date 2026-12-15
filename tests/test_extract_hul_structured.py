import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from extract_hul_structured import period, numeric, metric, parse_sheet


def test_quarter_and_annual_same_end():
    q=period('Audited quarter ended 31st March',2025)
    y=period('Audited year ended 31st March',2025)
    assert (q['period'],q['fy'],q['duration_months'])==('Q4','2024-25',3)
    assert (y['period'],y['duration_months'])==('FY',12)


def test_ytd_period():
    assert period('Unaudited six months ended 30th September',2025)['period']=='H1'
    assert period('Unaudited nine months ended 31st December',2025)['period']=='9M'


def test_ambiguous_or_invalid_header():
    with pytest.raises(ValueError):period('quarter ended year ended 31st March',2025)
    with pytest.raises(ValueError):period('six months ended 30th June',2025)


def test_numeric_guard():
    assert numeric({'data_type':'n','value':-12.5})=='-12.5'
    for cell in [None,{'data_type':'f','value':'=1+1','cached_value':2},{'data_type':'s','value':'12'},{'data_type':'n','value':True},{'data_type':'n','value':float('nan')}]:assert numeric(cell) is None


def test_scope_and_metric_allowlist():
    assert metric('PROFIT FOR THE PERIOD / YEAR (C = A+B)')=='profit_for_period'
    assert metric('Profit before tax from continuing operations')=='profit_before_tax_continuing'
    assert metric('Basic (in Rs.)') is None
    assert metric('Revenue from operations') is None


def fixture():
    vals={'D8':'CONSOLIDATED FINANCIAL RESULTS FOR THE QUARTER ENDED 30TH JUNE, 2025','D9':'(Rs in Crores)','D10':'Unaudited Results for the','I10':'Audited Results for the','D11':'quarter ended','F11':'Particulars','I11':'quarter ended','J11':'year ended','D12':'30th June','I12':'31st March','J12':'31st March','D13':2025,'E13':2024,'I13':2025,'J13':2025,'F14':'CONTINUING OPERATIONS','F15':'Sale of products','D15':100,'E15':90,'I15':80,'J15':350,'F16':'DISCONTINUED OPERATIONS','F17':'PROFIT FOR THE PERIOD (A+B)','D17':10,'E17':8,'I17':7,'J17':30}
    rows=[{'cells':[{'cell':k,'value':v,'data_type':'n' if isinstance(v,int) else 's'} for k,v in vals.items()]}]
    meta={'sheet':'SEBI Consolidated','merged_ranges':['D10:E10','D11:E11','D12:E12','I10:J10']}
    src={'slot_id':'HINDUNILVR-2025-26-Q1-QR','sha256':'a'*64,'path':'test.xlsx','expected_period_end':'2025-06-30'}
    return meta,rows,src


def test_merged_headers_both_sides_and_scope():
    m,r,s=fixture(); facts,skips=parse_sheet(m,r,s)
    assert len(facts)==8 and not skips
    idx={f['value_cell']:f for f in facts}
    assert idx['E15']['period_end']=='2024-06-30'
    assert idx['I15']['period']=='Q4' and idx['J15']['period']=='FY'
    assert idx['D15']['operations_scope']=='continuing_operations'
    assert idx['D17']['operations_scope']=='total_as_reported'
    assert all(f['approved_for_ingestion'] is False for f in facts)


def test_wrong_source_quarter_quarantinable():
    m,r,s=fixture();s['expected_period_end']='2026-09-30'
    with pytest.raises(ValueError,match='matching current quarter'):parse_sheet(m,r,s)
