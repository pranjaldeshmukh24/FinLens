import pytest
from src import evaluate_local_judge as m
from test_answer_local_query import store, pilot, F, N, encode, copy_spans, forbidden

def test_parse():
    assert m.parse(' PASS\n')=='pass'
    assert m.parse('FAIL')=='fail'
    assert m.parse('UNCERTAIN')=='uncertain'
    for x in ('PASS because correct','```PASS```','',None): assert m.parse(x)=='invalid'

def test_no_label_leak(store):
    e=m.evidence_view(store[1]); r=m.v1.answer(F,store[0],forbidden,forbidden)
    payload=m.judge_input(F,r,e)
    assert set(payload)=={'question','response','authorized_evidence'}
    assert set(payload['response'])=={'status','answer'} and len(e)==15
    assert all('approved_for_local_retrieval' not in x for x in e)

def test_permission(store):
    chunks=[dict(c) for c in store[1]]; chunks[0]['approved_for_local_retrieval']=False
    with pytest.raises(ValueError,match='Unauthorized'): m.evidence_view(chunks)

def test_structural_financial(store):
    r=m.v1.answer(F,store[0],forbidden,forbidden); idx={x['chunk_id']:x for x in store[1]}
    assert m.structural(r,idx) is None
    assert m.structural({**r,'value':'999'},idx)=='financial_metadata_mismatch'
    assert m.structural({**r,'sources':[]},idx)=='citation_mismatch'

def test_structural_narrative(store):
    r=m.v1.answer(N,store[0],encode,copy_spans); idx={x['chunk_id']:x for x in store[1]}
    assert m.structural(r,idx) is None
    assert m.structural({**r,'supporting_spans':['invented']},idx)=='unsupported_quote'
    assert m.structural({'status':'clarify','answer':'Clarify','sources':[{}]},idx)=='unexpected_sources_on_nonanswer'

def test_hybrid_preserves_failure(store):
    r=m.v1.answer(F,store[0],forbidden,forbidden)
    item={'id':'1','group':'test','question':F,'result':{**r,'value':'999'},'label':'fail','expected':'answer_as_reported'}
    rows=m.evaluate([item],store[1],lambda p:'PASS'); s=m.summarize(rows)['groups']['test']
    assert s['model_only']['false_passes']==1 and s['hybrid']['false_passes']==0

def test_invalid_not_pass(store):
    r=m.v1.answer(F,store[0],forbidden,forbidden)
    item={'id':'1','group':'test','question':F,'result':r,'label':'pass','expected':'answer_as_reported'}
    row=m.evaluate([item],store[1],lambda p:'PASS because')[0]
    assert row['model_verdict']=='invalid' and row['combined_verdict']=='uncertain'

def test_unreviewed_not_gold():
    r={'group':'a','label':'unreviewed','model_verdict':'pass','combined_verdict':'pass','structural_error':None,'judge_latency_ms':1}
    s=m.summarize([r])['groups']['a']['hybrid']; assert s['agreement'] is None and s['unscored']==1

def test_near_miss_not_structural(store):
    r=m.v1.answer(N,store[0],encode,copy_spans)
    item={'id':'1','group':'test','question':'Total outlets at year end?','result':r,'label':'fail','expected':'insufficient_evidence'}
    row=m.evaluate([item],store[1],lambda p:'FAIL')[0]
    assert row['structural_error'] is None and row['combined_verdict']=='fail'
