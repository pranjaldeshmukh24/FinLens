import pytest
from src import evaluate_reader_candidate as m
from test_experiment_narrative_sufficiency import candidate, Q, fail
from test_answer_local_query import store, pilot, encode, F, N


def prediction(q,text):
    a=text.index('3.4%'); return {'start':a,'end':a+4,'margin':2.,'span_score':3.,'null_score':1.}


def test_best_span_context_only():
    p=m.best_span([1,100,2,0],[1,100,0,3],[(0,0),(0,4),(0,3),(4,7)],[None,0,1,1],0)
    assert p=={'start':0,'end':7,'span_score':5.,'null_score':2.,'margin':3.}


def test_null_margin():
    p=m.best_span([3,1],[3,1],[(0,0),(0,2)],[None,1],0)
    assert p['margin']==-4


def test_invalid_logits():
    with pytest.raises(ValueError,match='Nonfinite'): m.best_span([float('nan')],[1],[(0,0)],[None],0)


def test_no_context():
    assert m.best_span([1],[1],[(0,0)],[None],0)['margin'] is None


def test_rewrite_financial_variants():
    q='How much consolidated interest did HDFC Bank earn in the three months ending 30 June 2023?'
    assert m.financial_rewrite(q)==F.replace('June 30, 2023','2023-06-30')
    assert m.financial_rewrite("Show Reliance Industries' consolidated total assets at the end of March 2024 (March 31).")


def test_rewrite_does_not_guess():
    for q in ("What were HDFC Bank's total assets as of March 31, 2024?", "What was Reliance's consolidated profit for the period?", F[:-1]+' in USD?', F[:-1]+' and explain why?', 'Should I buy HDFC Bank?', F[:-1]+' attributable to owners?'):
        assert m.financial_rewrite(q) is None


def test_reader_exact_offsets_and_citation():
    t,r=m.reader_select(Q,candidate(),prediction)
    assert t['raw_extract']=='3.4%' and r['supporting_spans']==['The world GDP grew at 3.4% in 2025.']
    assert r['sources'][0]['locator']=={'pdf_page':53} and t['qa_model_called']


def test_reader_rejects_null_and_wrong_offset():
    for p in ({'margin':0,'start':0,'end':3},{'margin':1,'start':-1,'end':3},{'margin':1,'start':0,'end':9999}):
        _,r=m.reader_select(Q,candidate(),lambda *_:p); assert r is None


def test_reader_rejects_nonnumeric_quantity():
    q="According to TCS's FY 2025-26 annual report, how many employees did it have?"
    t,r=m.reader_select(q,candidate(),lambda *_:{'start':0,'end':9,'margin':9})
    assert r is None and t['reader_status']=='quantity_without_numeric_extract'


def test_reader_honors_gate():
    for c in ([],candidate(.1),candidate(financial_year='2024-25'),candidate(calculation_allowed=True)):
        t,r=m.reader_select(Q,c,fail); assert r is None and not t['qa_model_called']


def test_financial_integrated(store):
    q='How much consolidated interest did HDFC Bank earn in the three months ending 30 June 2023?'
    r,t=m.answer(q,store[0],fail,fail)
    assert r['status']=='answer_as_reported' and r['value']=='51168.14' and t['path']=='normalized_financial'
    assert m.answer(F[:-1]+' in USD?',store[0],fail,fail)[0]['status']=='clarify'


def test_baseline_and_reader_fallback(store):
    r,t=m.answer(N,store[0],encode,fail); assert r['status']=='answer_with_attribution' and t['path']=='existing_baseline'
    q="In TCS's FY 2025-26 annual report, what percentage did it give for global GDP growth in 2025?"
    r,t=m.answer(q,store[0],encode,prediction)
    assert r['status']=='answer_with_attribution' and t['qa_model_called'] and '3.4%' in r['answer']
    r,t=m.answer('Should I buy TCS shares?',store[0],fail,fail); assert r['status']=='restricted'
