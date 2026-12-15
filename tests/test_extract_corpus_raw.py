import io
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from extract_corpus_raw import route_page, sheet_basis, jobs, extract_workbook, extract_one
from openpyxl import Workbook


def test_low_text():
    assert 'low_text_visual_review' in route_page('',1)
    assert 'contains_images' in route_page('',1)


def test_financial_and_encoding():
    flags=route_page('Statement of profit and loss (cid:12)')
    assert 'financial_statement_candidate' in flags and 'possible_encoding_problem' in flags


def test_basis():
    assert sheet_basis('SEBI Consolidated')=='consolidated_candidate'
    assert sheet_basis('SEBI Standalone')=='standalone_candidate'
    assert sheet_basis('Notes')=='unknown'


def test_jobs(tmp_path):
    row={'Ticker':'HINDUNILVR','FY':'2025-26','Period':'Q1','Slot ID':'HINDUNILVR-2025-26-Q1-QR'}
    files=[p for _,p in jobs(tmp_path,[row])]
    assert len(files)==2 and files[1].parent.name=='quarterly_results_excel'
    assert list(jobs(tmp_path,[row],'TCS'))==[]


def test_workbook(tmp_path):
    p=tmp_path/'test.xlsx'; wb=Workbook(); ws=wb.active; ws.title='Consolidated'; ws.merge_cells('A1:B1'); ws['A1']='Revenue'; ws['B2']=123; ws['C2']='=B2*2'; wb.save(p); wb.close()
    stream=io.StringIO(); counts=extract_workbook(p,stream); records=[json.loads(line) for line in stream.getvalue().splitlines()]
    assert counts['formula_cells']==1 and counts['formula_cache_missing']==1
    assert records[0]['merged_ranges']==['A1:B1']
    assert records[2]['cells'][0]['cell']=='B2' and records[2]['cells'][0]['value']==123
    assert records[2]['cells'][1]['cached_value'] is None


def test_missing(tmp_path):
    row={'Ticker':'TCS','Slot ID':'TCS-2025-26-Q4-QR'}
    assert extract_one(tmp_path,row,tmp_path/'missing.pdf',tmp_path)['status']=='missing'
