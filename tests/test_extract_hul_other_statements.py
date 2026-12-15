import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from extract_hul_other_statements import kind_basis, dated_header, parse_sheet, point
from extract_hul_structured import period

def fixture(name,vals,merges=None,expected='2025-03-31'):
    return {'sheet':name,'merged_ranges':merges or []},[{'cells':[{'cell':k,'value':v,'data_type':'n' if isinstance(v,int) else 's'} for k,v in vals.items()]}],{'slot_id':'DEMO','sha256':'a'*64,'path':'test.xlsx','expected_period_end':expected}

def balance():
    return fixture('BL Consolidated',{'B1':'CONSOLIDATED BALANCE SHEET AS AT 31ST MARCH, 2025','G2':'(Rs in Crores)','G3':'Audited','G4':'As at 31st March, 2025','H4':'As at 31st March, 2024','E5':'ASSETS','E6':'Non-current assets','E7':'Financial assets','E8':'- Investments','G8':1,'H8':2,'E9':'Current assets','E10':'Financial assets','E11':'- Investments','G11':3,'H11':4,'E12':'TOTAL - ASSETS','G12':4,'H12':6,'E13':'EQUITY AND LIABILITIES','E14':'Current liabilities','E15':'Financial liabilities','E16':'- Trade payables','E17':'total outstanding dues of creditors','G17':1,'H17':2,'E18':'- Other financial liabilities','G18':3,'H18':4,'E19':'TOTAL - EQUITY AND LIABILITIES','G19':4,'H19':6},['G3:H3'])

def segment():
    return fixture('Segmental Standalone',{'C1':'STANDALONE SEGMENT WISE REVENUE, RESULTS, ASSETS AND LIABILITIES','C2':'(Rs. in Crores)','D3':'Audited quarter ended','F3':'Particulars','I3':'Audited year ended','D4':'31st March','I4':'31st March','D6':2025,'E6':2024,'I6':2025,'J6':2024,'F7':'Segment Revenue','F8':'- Demo','D8':10,'E8':8,'I8':40,'J8':32,'F9':'Segment Assets','F10':'- Demo','D10':100,'E10':80,'I10':100,'J10':80,'F11':'Segment Liabilities','F12':'Total Liabilities','D12':20,'E12':10,'I12':20,'J12':10},['D3:E3','D4:E4','I3:J3','I4:J4'])

def test_sheet_aliases():
    assert kind_basis('Segment Standalone')==('segment','standalone')
    assert kind_basis('BL Consolidated')==('balance_sheet','consolidated')
    assert kind_basis('SEBI Consolidated') is None

def test_dates_and_period_kinds():
    assert dated_header('As at\n30th September, 2025','unaudited','balance_sheet')['duration_months']==0
    assert dated_header('Six months ended 30th September, 2025','unaudited','cash_flow')['duration_months']==6
    assert point(period('quarter ended 31st March',2025))['period']=='Q4'
    with pytest.raises(ValueError):dated_header('Year ended 31st March, 2025','audited','balance_sheet')

def test_balance_hierarchy_and_totals():
    f,_=parse_sheet(*balance());i={x['value_cell']:x for x in f}
    assert i['G8']['section_path']!=i['G11']['section_path']
    assert i['G12']['section_path']==['assets']
    assert i['G19']['section_path']==['equity and liabilities']
    assert i['G17']['section_path'][-1]=='- trade payables'
    assert i['G18']['section_path'][-1]=='financial liabilities'
    assert all(x['duration_months']==0 and not x['approved_for_ingestion'] for x in f)

def test_segment_original_columns_and_stock_dates():
    f,_=parse_sheet(*segment());i={x['value_cell']:x for x in f}
    assert i['D8']['duration_months']==3 and i['I8']['duration_months']==12
    assert i['D10']['duration_months']==i['I10']['duration_months']==0
    assert i['D10']['original_column_period']['duration_months']==3
    assert i['I10']['original_column_period']['duration_months']==12
    assert i['D10']['candidate_id']!=i['I10']['candidate_id']

def test_missing_unit_rejected():
    m,r,s=balance();r[0]['cells']=[c for c in r[0]['cells'] if c['cell']!='G2']
    with pytest.raises(ValueError,match='INR crore'):parse_sheet(m,r,s)

def test_wrong_period_and_missing_total_rejected():
    m,r,s=balance();s['expected_period_end']='2026-03-31'
    with pytest.raises(ValueError,match='current filing'):parse_sheet(m,r,s)
    m,r,s=balance();r[0]['cells']=[c for c in r[0]['cells'] if c['cell']!='E19']
    with pytest.raises(ValueError,match='terminal'):parse_sheet(m,r,s)

def test_cash_flow_open_close_and_sign():
    f,_=parse_sheet(*fixture('Cash Flow Standalone',{'C1':'AUDITED STANDALONE STATEMENT OF CASH FLOWS FOR THE YEAR ENDED 31ST MARCH, 2025','F2':'(Rs in Crores)','E3':'Year ended 31st March, 2025','F3':'Year ended 31st March, 2024','D4':'CASH FLOWS FROM OPERATING ACTIVITIES:','D5':'Net cash flows generated from operating activities','E5':10,'F5':9,'D6':'CASH FLOWS FROM INVESTING ACTIVITIES:','D7':'Purchase of assets','E7':-5,'F7':-4,'D8':'Net increase in cash and cash equivalents','E8':5,'F8':5,'D9':'Add: Cash and cash equivalents at the beginning of the year','E9':20,'F9':15,'D10':'Cash and cash equivalents at the end of the year','E10':25,'F10':20,'D11':'Components of cash and cash equivalents','E11':25,'F11':20}));i={x['value_cell']:x for x in f}
    assert i['E7']['value']=='-5' and i['E7']['section_path']==['cash flows from investing activities']
    assert i['E9']['measurement_role']=='opening_balance' and i['E10']['measurement_role']=='closing_balance'
    assert 'E11' not in i
