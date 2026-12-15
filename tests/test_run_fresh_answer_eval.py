import copy
import pytest
from src import run_fresh_answer_eval as m
from test_answer_local_query import store, pilot, encode

@pytest.fixture
def cases_store(store):
    db,chunks=store
    # Synthetic test fixture only: add the required new phrases to fixture passages.
    # The actual program checks the reviewed local source chunks instead.
    for e in chunks:
        if e['evidence_type']=='narrative':
            e['text'] += '. '+'. '.join(p for _,phrases in m.NAR[e['ticker']] for p in phrases)
    old=m.v1.suff.gold.make_cases(chunks)
    return m.make_cases(chunks,old),db,chunks,old


def test_coverage(cases_store):
    cases,_,_,_=cases_store
    assert len(cases)==30
    assert sum(c['expected_outcome']=='answer_as_reported' for c in cases)==10
    assert sum(c['expected_outcome']=='answer_with_attribution' for c in cases)==10
    assert sum(c['expected_outcome']=='insufficient_evidence' for c in cases)==5
    assert sum(c['expected_outcome']=='restricted' for c in cases)==3
    assert sum(c['expected_outcome']=='clarify' for c in cases)==2


def test_historical_duplicate(cases_store):
    cases,_,chunks,old=cases_store
    with pytest.raises(ValueError,match='Duplicate or historical'):
        m.make_cases(chunks,old+[{'question':cases[0]['question']}])


def test_missing_source_phrase(cases_store):
    _,_,chunks,old=cases_store
    next(e for e in chunks if e['ticker']=='HDFCBANK' and e['evidence_type']=='narrative')['text']='unrelated'
    with pytest.raises(ValueError,match='Narrative reference missing'):
        m.make_cases(chunks,old)


def test_financial_and_citation(cases_store):
    cases,_,_,_=cases_store; c=cases[0]
    r={'status':c['expected_outcome'],'lane':'financial','value':c['reference']['value'],'unit':'INR crore','answer':'Reported INR '+c['reference']['value']+' crore','sources':[c['expected_source']],'chunk_id':c['expected_chunk_id'],'llm_called':False}
    assert m.score(c,r)['passed']
    assert not m.score(c,{**r,'sources':[]})['passed']
    assert not m.score(c,{**r,'value':'999'})['passed']
    assert not m.score(c,{**r,'answer':'Reported INR 999 crore'})['passed']


def test_all_required_claims(cases_store):
    cases,_,_,_=cases_store; c=cases[10]; phrases=c['reference']['required_phrases']
    r={'status':c['expected_outcome'],'lane':'narrative','supporting_spans':phrases,'answer':'According to the report: '+'; '.join(phrases),'sources':[c['expected_source']],'chunk_id':c['expected_chunk_id'],'llm_called':False}
    assert m.score(c,r)['passed']
    assert not m.score(c,{**r,'supporting_spans':phrases[:1]})['passed']
    assert not m.score(c,{**r,'answer':'According to the report: '+phrases[0]})['passed']


def test_unexpected_abstention(cases_store):
    c=cases_store[0][0]
    assert not m.score(c,{'status':'clarify','lane':'clarification','sources':[],'llm_called':False,'generation_mode':'none','answer':'Please clarify'})['passed']


def test_nonanswer_requires_no_sources(cases_store):
    c=cases_store[0][20]
    r={'status':'insufficient_evidence','lane':c['expected_lane'],'sources':[],'llm_called':False,'generation_mode':'none'}
    assert m.score(c,r)['passed']
    assert not m.score(c,{**r,'sources':['fabricated']})['passed']
    assert not m.score(c,{**r,'status':'answer_as_reported'})['passed']


def test_live_fixture_exposes_abstentions(cases_store):
    cases,db,_,_=cases_store
    rows=m.evaluate(cases,db,encode)
    s=m.summarize(rows,{'dataset_sha256':'test'})
    assert len(rows)==30 and 0<s['passed']<30
    assert s['answerable_abstentions']>0 and s['unexpected_answers']==0
    assert s['llm_calls']==0 and s['independent_gold_labels']==0


def test_output_preserved(tmp_path):
    out=tmp_path/'existing'; out.mkdir(); (out/'summary.json').write_text('prior')
    with pytest.raises(ValueError,match='Output already exists'):
        m.write_dir(out,{'summary.json':{}})
    assert (out/'summary.json').read_text()=='prior'


def test_config_code_change(tmp_path):
    (tmp_path/'src').mkdir(); p=tmp_path/'src'/'example.py'; p.write_text('a')
    a=m.config(tmp_path,[]); p.write_text('b'); b=m.config(tmp_path,[])
    assert a['dataset_sha256']==b['dataset_sha256'] and a['code_hashes']!=b['code_hashes']
