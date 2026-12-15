import json
import pytest
from src import experiment_query_understanding as m

Q='How much consolidated interest did HDFC Bank earn in the three months ending 30 June 2023?'
A={'ticker':'HDFCBANK','metric':'interest_earned','period_end':'2023-06-30','duration_months':3,'basis':'consolidated','evidence_type':'quarterly'}

def test_anchors_interest(): assert m.anchors(Q)==A

def test_anchors_assets():
    a=m.anchors("Show Reliance Industries' consolidated total assets at the end of March 2024 (March 31).")
    assert a['period_end']=='2024-03-31' and a['duration_months']==0

def test_ambiguous_basis(): assert m.anchors(Q.replace('consolidated ','')) is None

def test_ambiguous_date(): assert m.anchors(Q.replace('30 June 2023','June 2023')) is None

def test_policy_no_call():
    def fail(_): raise AssertionError('model called')
    assert m.plan('Should I buy HDFC Bank stock?',fail)['model_status']=='policy_not_called'

def test_fence(): assert m.parse('```json\n'+json.dumps(A)+'\n```')==A

def test_extra_duplicate_wrong_type():
    assert m.parse(json.dumps({**A,'value':1})) is None
    assert m.parse(json.dumps({**A,'duration_months':True})) is None
    assert m.parse(json.dumps(A)[:-1]+',"ticker":"HDFCBANK"}') is None

def test_wrong_model_fields():
    r=m.plan(Q,lambda _:json.dumps({**A,'period_end':'2024-06-30'}))
    assert r['hybrid_args'] is None and r['anchor_args']==A

def test_correct_model_fields(): assert m.plan(Q,lambda _:json.dumps(A))['hybrid_args']==A

def test_missing_fields_never_inferred(): assert m.plan(Q.replace('consolidated ',''),lambda _:json.dumps(A))['hybrid_args'] is None
