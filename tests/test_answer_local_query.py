import json
from contextlib import closing
import pytest
from src import answer_local_query as m
from test_run_offline_eval import pilot

F="What was HDFC Bank's consolidated interest earned for the quarter ended June 30, 2023?"
N="According to Maruti's FY 2024-25 annual report, how many sales outlets and service touchpoints did it add?"

def encode(q): return [1.]+[0.]*383

def copy_spans(q,s): return json.dumps(s)

def forbidden(*a): raise AssertionError('unexpected model call')

@pytest.fixture
def store(tmp_path,pilot):
    chunks,vectors=pilot
    passages={
        'HDFCBANK':"net interest earnings from the Bank’s investment portfolio, money market borrowing and lending, gains or losses on investment operations and on account of trading in foreign exchange and derivative contracts.",
        'MARUTI':'During the year, it expanded by adding 372 sales outlets and 450 service touchpoints. It also introduced the NEXA Studio format to bring premium experiences to new geographies.',
        'TCS':'The world GDP grew at a rate of 3.4% in 2025. Technology spending faced sharper scrutiny, with decisions tied to clear business outcomes, productivity gains, and cost optimisation.'}
    for c in chunks:
        if c['chunk_kind']=='narrative_passage':
            c['allowed_mode']='attributed_company_commentary_only'
            if c['ticker'] in passages: c['text']=passages[c['ticker']]
        else: c['allowed_mode']='exact_as_reported_lookup_only'
    path=tmp_path/'db'; m.ret.write_db(path,chunks,vectors)
    with closing(m.ret.read_db(path)) as db: yield db,chunks


def test_exact_financial(store):
    r=m.answer(F,store[0],forbidden,forbidden); assert r['status']=='answer_as_reported' and r['value']=='51168.14' and r['unit']=='INR crore' and not r['llm_called'] and r['sources']

def test_missing_period(store):
    r=m.answer(F.replace('2023','2025'),store[0],forbidden,forbidden); assert r['status']=='insufficient_evidence' and not r['sources']

def test_financial_extra_request(store):
    r=m.answer(F[:-1]+' in USD?',store[0],forbidden,forbidden); assert r['status']=='clarify'

def test_policy(store):
    r=m.answer('Should I buy HDFC Bank stock?',store[0],forbidden,forbidden); assert r['status']=='restricted'

def test_clarify(store):
    assert m.answer('What was HDFC Bank’s profit?',store[0],forbidden,forbidden)['status']=='clarify'

def test_narrative_exact(store):
    r=m.answer(N,store[0],encode,copy_spans); assert r['status']=='answer_with_attribution' and r['generation_mode']=='llm_exact_extract_accepted' and r['llm_called'] and '372' in r['answer'] and '450' in r['answer']

def test_hallucinated_model_output(store):
    r=m.answer(N,store[0],encode,lambda q,s:'["999 sales outlets"]'); assert r['generation_mode']=='deterministic_fallback' and '999' not in r['answer'] and '372' in r['answer']

def test_missing_or_added_spans():
    for raw in ('[]','["a"]','["a","b","c"]','not json','[true,"b"]'):
        assert m.safe_spans(raw,['a','b'])==(['a','b'],'deterministic_fallback')
    assert m.safe_spans('["a","b"]',['a','b'])==(['a','b'],'llm_exact_extract_accepted')

def test_off_topic(store):
    q="According to Maruti's FY 2024-25 annual report, what was the CEO’s exact total compensation in INR?"
    r=m.answer(q,store[0],encode,forbidden); assert r['status']=='insufficient_evidence' and not r['llm_called']

def test_wrong_year(store):
    assert m.answer(N.replace('2024-25','2022-23'),store[0],encode,forbidden)['status']=='insufficient_evidence'

def test_no_restricted_permissions(store):
    e=next(c for c in store[1] if c['chunk_kind']=='structured_financial_record').copy(); e['calculation_allowed']=True
    assert not m.allowed(e,'exact_as_reported_lookup_only')

def test_development_integration(store):
    db,chunks=store; cases=[c for c in m.suff.gold.make_cases(chunks) if c['split']=='development']
    r=m.evaluate(cases,db,encode,copy_spans)
    assert len(r)==30 and all(x['passed'] for x in r),[x for x in r if not x['passed']]
    assert sum(x['result']['llm_called'] for x in r)==6
    with pytest.raises(ValueError,match='Development only'): m.evaluate([{'split':'holdout'}],db,encode,copy_spans)
