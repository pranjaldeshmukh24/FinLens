import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from answer_local import answer,parse,REF_KEYS
from chunk_verified_facts import fact_line
import pytest
F=dict(fact_id='f1',ticker='TCS',slot_id='synthetic',pdf_page=1,sha256='test',source_url='synthetic',source_locator={},benchmark_case_id='test',metric='Revenue from operations',period='quarter ended 2026-03-31',value='123',currency='INR',unit='crore',reporting_basis='consolidated')
Q='What was TCS revenue from operations in Q4 FY2025-26?'
H=dict(text=fact_line(F),complete_fact_ids=['f1'],partial_fact_ids=[],source_refs=[{k:F[k] for k in REF_KEYS}])
def test_exact(): assert answer(Q,[H],[F])['status']=='answered'
def test_missing_metric(): assert answer('What were TCS carbon emissions in FY2025-26?',[H],[F])['status']=='insufficient_evidence'
def test_empty(): assert answer('What was Maruti Suzuki revenue?',[],[F])['reason']=='no_retrieved_chunks'
def test_wrong_period(): assert answer(Q.replace('Q4','Q3'),[H],[F])['status']=='insufficient_evidence'
def test_partial(): assert answer(Q,[{**H,'complete_fact_ids':[],'partial_fact_ids':['f1']}],[F])['status']=='insufficient_evidence'
def test_other_company(): assert answer(Q.replace('TCS','HUL'),[H],[F])['status']=='insufficient_evidence'
def test_advice(): assert answer('Should I buy TCS?', [H],[F])['status']=='unsupported'
def test_tampered():
    with pytest.raises(ValueError): answer(Q,[{**H,'text':'wrong'}],[F])
def test_period(): assert parse('What was TCS other income in Q1 FY2025-26?')['period']=='quarter ended 2025-06-30'
