import sys,json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import generate_synthetic as g
F=g.fixture()[0]; Q=g.CASES[0][1]
def valid(): return json.dumps({'fact_id':F['fact_id'],'answer':g.forms(F)[0]})
def test_valid(): assert g.validate(valid(),F)
def test_wrong_number(): assert not g.validate(valid().replace('1,234','9,999'),F)
def test_wrong_citation(): assert not g.validate(valid().replace('SYN-1','SYN-9'),F)
def test_extra_claim(): assert not g.validate(json.dumps({'fact_id':'SYN-1','answer':g.forms(F)[0]+' Buy now.'}),F)
def test_malformed(): assert not g.validate('not JSON',F)
def test_nonfixture_blocked():
    with pytest.raises(ValueError): g.generate(None,{**F,'value':'99999'},Q,True)
def test_real_question_blocked():
    with pytest.raises(ValueError): g.generate(None,F,'What was TCS revenue?',True)
class FakeModel:
    max_seq_length=512
    def tokenizer(self,text,**kw): return {'input_ids':list(range(len(text.split())+2))}
    def encode(self,text,**kw):
        v=np.zeros(384,dtype=np.float32); v[0]=1
        return np.tile(v,(len(text),1)) if isinstance(text,list) else v
class FakeClient:
    def __init__(self,raw):
        self.calls=0
        def create(**kwargs):
            self.calls+=1
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=raw))],usage=SimpleNamespace(prompt_tokens=5,completion_tokens=5,total_tokens=10))
        self.chat=SimpleNamespace(completions=SimpleNamespace(create=create))
def test_all_dry():
    results=g.run(FakeModel()); assert len(results)==7 and all(r['passed'] for r in results) and not any(r['generation']['api_attempted'] for r in results)
def test_live_rejected_fallback():
    client=FakeClient('bad'); result=g.generate(client,F,Q,True); assert result['status']=='validator_rejected_fallback' and '1,234' in result['answer'] and client.calls==1
def test_live_accepted():
    client=FakeClient(valid()); result=g.generate(client,F,Q,True); assert result['status']=='llm_accepted' and result['usage']['total_tokens']==10
