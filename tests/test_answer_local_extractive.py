import pytest
from src import answer_local_extractive as m
from test_answer_local_query import store, pilot, F, N, encode, copy_spans, forbidden


def test_financial_unchanged(store):
    r=m.answer(F,store[0],forbidden)
    assert r==m.v1.answer(F,store[0],forbidden,forbidden)


def test_narrative_equivalent_without_model(store):
    r=m.answer(N,store[0],encode)
    old=m.v1.answer(N,store[0],encode,copy_spans)
    assert m.equivalent(r,old) and r['llm_called'] is False and r['generation_mode']=='deterministic_extractive'


def test_off_topic(store):
    r=m.answer("According to Maruti's FY 2024-25 annual report, what was the CEO’s exact total compensation in INR?",store[0],encode)
    assert r['status']=='insufficient_evidence' and not r['sources'] and not r['llm_called']


def test_wrong_year(store):
    assert m.answer(N.replace('2024-25','2022-23'),store[0],encode)['status']=='insufficient_evidence'


def test_policy_and_clarification(store):
    assert m.answer('Should I buy HDFC Bank stock?',store[0],forbidden)['status']=='restricted'
    assert m.answer('What was HDFC Bank’s profit?',store[0],forbidden)['status']=='clarify'


def test_equivalence_detects_citation_or_text_change():
    r={'answer':'a','sources':['a'],'llm_called':True,'generation_mode':'old'}
    assert m.equivalent(r,{**r,'llm_called':False,'generation_mode':'new'})
    assert not m.equivalent(r,{**r,'sources':['b']})
    assert not m.equivalent(r,{**r,'answer':'b'})


def test_development_integration(store):
    db,chunks=store; cases=[c for c in m.v1.suff.gold.make_cases(chunks) if c['split']=='development']
    old=m.v1.evaluate(cases,db,encode,lambda q,s:'invalid')
    rows=m.evaluate(cases,db,encode,old); summary=m.summarize(rows)
    assert len(rows)==30 and summary['passed']==30 and summary['same_answer_and_evidence_as_v1']==30
    assert summary['llm_calls']==0 and summary['generation_model_loaded'] is False
    assert summary['by_generation_mode']['deterministic_extractive']==6
    assert summary['holdout_cases_executed']==0


def test_holdout_rejected(store):
    with pytest.raises(ValueError,match='Development only'):
        m.evaluate([{'split':'holdout'}],store[0],encode,[])


def test_alignment_rejected(store):
    with pytest.raises(ValueError,match='alignment'):
        m.evaluate([{'split':'development','case_id':'a'}],store[0],encode,[{'case_id':'b'}])


def test_baseline_code_tamper(tmp_path):
    (tmp_path/'src').mkdir(); (tmp_path/'src/answer_local_query.py').write_text('modified')
    with pytest.raises(ValueError,match='implementation changed'):
        m.load_baseline(tmp_path,[])
