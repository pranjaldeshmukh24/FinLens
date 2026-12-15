import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from evaluate_grounding import audit

def fixture():
    f=dict(fact_id='a',ticker='TCS',slot_id='TCS-2025-26-Q4-QR',pdf_page=9,sha256='hash',metric='Revenue',period='quarter ended 2026-03-31',value='100',currency='INR',unit='crore',reporting_basis='consolidated')
    e=dict(status='answered',value='100',unit='INR crore',evidence=[f]);o=dict(status='answered',fact_ids=['a'],citations=[dict(f)],answer='TCS — Revenue, quarter ended 2026-03-31 (consolidated): INR 100 crore. [TCS-2025-26-Q4-QR, PDF p. 9]');return e,o

def test_valid():
    e,o=fixture();assert audit(e,o,{'a'})['correct']
def test_missing_retrieval():
    e,o=fixture();assert not audit(e,o,set())['grounded']
def test_wrong_page():
    e,o=fixture();o['citations'][0]['pdf_page']=8;assert not audit(e,o,{'a'})['citation']
def test_extra_claim():
    e,o=fixture();o['answer']+=' Buy TCS.';assert not audit(e,o,{'a'})['grounded']
def test_refusal():
    e=dict(status='unsupported',evidence=[]);o=dict(status='unsupported',answer='I cannot answer this question from the available verified evidence.');assert audit(e,o,set())['correct'];o['answer']+=' Buy TCS.';assert not audit(e,o,set())['correct']
