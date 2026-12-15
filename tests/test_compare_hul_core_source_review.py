import sys
import json
from pathlib import Path
from collections import Counter
from copy import deepcopy
import pytest
from openpyxl import Workbook
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from compare_hul_core_source_review import compare, read_source, VERSION
from build_candidate_register import source_path


def sample():
    slot='HINDUNILVR-2025-26-Q3-QR'; ticker='HINDUNILVR'
    q={'ticker':ticker,'slot_id':slot,'metric':'sale_of_products','review_id':'r','observation_id':'o','source_path':str(source_path(ticker,slot)),'source_sha256':'a'*64,'locator':{'format':'xlsx','sheet':'SEBI Consolidated','value_cell':'D19','label_cell':'G19'},'period_end':'2025-12-31','duration_months':3,'basis':'consolidated','group_status':'repeated_agreement','operations_scope_hint':'continuing_operations','review_flags':['independent_financial_validation_pending']}
    w=Workbook();s=w.active;s.title='SEBI Consolidated'
    for c,v in {'C10':'CONSOLIDATED FINANCIAL RESULTS FOR THE QUARTER AND NINE MONTHS ENDED 31ST DECEMBER, 2025','L11':'(Rs in Crores)','D13':'the quarter ended','D14':'31st December','D15':2025,'G17':'CONTINUING OPERATIONS','G19':'Sale of products','D19':123}.items():s[c]=v
    e={'review_id':'r','observation_id':'o','source_sha256':'a'*64,'candidate_value':'123','normalized_value':'123','unit_candidate':'INR crore'}
    return q,w,e


def test_exact_source_and_match():
    q,w,e=sample();r=read_source(q,w,'a'*64)
    assert r['source_value']=='123' and r['operations_scope']=='continuing_operations'
    result=compare([q],[e],[r])[0]
    assert result['status']=='exact_numeric_unit_match' and result['approved_for_ingestion'] is False
    assert result['independent_human_review'] is False


def test_numeric_mismatch():
    q,w,e=sample();r=read_source(q,w,'a'*64);e.update(candidate_value='124',normalized_value='124')
    assert compare([q],[e],[r])[0]['status']=='numeric_mismatch'


def test_unit_mismatch():
    q,w,e=sample();r=read_source(q,w,'a'*64);e['unit_candidate']='INR million'
    assert compare([q],[e],[r])[0]['status']=='unit_mismatch'


def test_wrong_period_or_unit_rejected():
    q,w,e=sample();w.active['D15']=2024
    with pytest.raises(ValueError,match='Quarter date mismatch'):read_source(q,w,'a'*64)
    w.active['D15']=2025;w.active['L11']='(Rs in Lakhs)'
    with pytest.raises(ValueError,match='Currency unit mismatch'):read_source(q,w,'a'*64)


def test_changed_source_and_wrong_column_rejected():
    q,w,e=sample()
    with pytest.raises(ValueError,match='Source checksum mismatch'):read_source(q,w,'b'*64)
    q['locator']['value_cell']='E19';w.active['E19']=123
    with pytest.raises(ValueError,match='Row/column alignment mismatch'):read_source(q,w,'a'*64)


def test_formula_and_wrong_metric_rejected():
    q,w,e=sample();w.active['D19']='=100+23'
    with pytest.raises(ValueError,match='Not a literal numeric'):read_source(q,w,'a'*64)
    w.active['D19']=123;w.active['G19']='Revenue from operations'
    with pytest.raises(ValueError,match='Metric label mismatch'):read_source(q,w,'a'*64)


def test_scope_and_identity_protected():
    q,w,e=sample();r=read_source(q,w,'a'*64);r['operations_scope']='total_as_reported'
    with pytest.raises(ValueError,match='Scope mismatch'):compare([q],[e],[r])
    r=read_source(q,w,'a'*64);e['observation_id']='different'
    with pytest.raises(ValueError,match='Candidate identity mismatch'):compare([q],[e],[r])


def test_frozen_reference_counts():
    base=Path(__file__).resolve().parents[1]/'data/processed/extraction/core_validation_v1'
    ref=json.loads((base/'hul_source_reference_v1.json').read_text());r=ref['readings']
    assert ref['version']==VERSION and len(r)==36 and len({x['review_id'] for x in r})==36
    assert len({x['slot_id'] for x in r})==12
    assert Counter(x['operations_scope'] for x in r)=={'as_reported_unspecified':20,'continuing_operations':4,'total_as_reported':12}
    assert sum(x['group_status']=='precision_artifact_candidate' for x in r)==1
