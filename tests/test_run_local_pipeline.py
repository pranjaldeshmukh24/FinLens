import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import numpy as np
import pytest
from run_local_pipeline import LocalPipeline, STRATEGIES
from answer_local import REF_KEYS
from chunk_verified_facts import fact_line

Q='What was TCS revenue from operations in Q4 FY2025-26?'
F=[dict(fact_id=i,ticker='TCS',metric=m,period=p,value=v,currency='INR',unit='crore',reporting_basis='consolidated',slot_id='synthetic',pdf_page=1,sha256='test',source_url='synthetic',source_locator={},benchmark_case_id=row) for i,m,p,v,row in [('a','Revenue from operations','quarter ended 2026-03-31','70698','r1'),('b','Revenue from operations','quarter ended 2025-03-31','64479','r1'),('c','Profit for the period','quarter ended 2026-03-31','13784','r2')]]
class FakeModel:
    def __init__(self): self.calls=[]
    def tokenizer(self,text,**kw): return {'input_ids':[0,1]}
    def encode(self,text,**kw):
        self.calls.append(text); v=np.zeros(384,dtype=np.float32); v[0]=1; return v

def pipeline():
    records=[dict(chunk_id=f['fact_id'],text=fact_line(f),complete_fact_ids=[f['fact_id']],partial_fact_ids=[],source_refs=[{k:f[k] for k in REF_KEYS}],token_count_including_special=20) for f in F]
    vectors=np.zeros((3,384),dtype=np.float32); vectors[:,0]=1
    return LocalPipeline(FakeModel(),{s:(records,vectors) for s in STRATEGIES},F,'test')

def check(t,status):
    assert t['api_attempts']==0 and t['cloud_ingestion_allowed'] is False
    assert all(r['outcome']['status']==status for r in t['strategies'].values())

def test_lookup():
    p=pipeline(); t=p.run(Q); check(t,'answered'); assert t['ticker_filter']=='TCS'; assert len(p.model.calls)==1

def test_unfiltered():
    t=pipeline().run(Q,unfiltered=True); check(t,'answered'); assert t['ticker_filter'] is None

def test_yoy():
    p=pipeline(); t=p.run(Q,operation='yoy'); check(t,'calculated'); assert len(p.model.calls)==2
    assert all(r['outcome']['result']=='9.65' for r in t['strategies'].values())

def test_ratio():
    t=pipeline().run(Q.replace('revenue from operations','profit for the period'),operation='ratio',denominator_metric='Revenue from operations'); check(t,'calculated')
    assert all(r['outcome']['result']=='19.50' for r in t['strategies'].values())

def test_missing_metric(): check(pipeline().run(Q.replace('revenue from operations','carbon emissions')),'insufficient_evidence')
def test_missing_company(): check(pipeline().run(Q.replace('TCS','Maruti Suzuki')),'insufficient_evidence')
def test_unsupported():
    p=pipeline(); check(p.run('Should I buy TCS?'),'unsupported'); assert not p.model.calls

def test_missing_period():
    p=pipeline(); check(p.run('What was TCS revenue from operations?'),'clarification_required'); assert not p.model.calls

def test_missing_operand(): check(pipeline().run(Q,operation='yoy',top_k=1),'insufficient_evidence')
def test_wrong_parameters():
    with pytest.raises(ValueError): pipeline().run(Q,operation='ratio')
