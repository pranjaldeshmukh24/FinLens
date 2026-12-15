import pytest
from contextlib import closing
from src import online_eval_shadow as m
from test_answer_local_query import store, pilot, encode, F, forbidden
from test_evaluate_reader_candidate import prediction

@pytest.fixture
def log(tmp_path):
    with closing(m.connect(tmp_path/'events.sqlite3',True)) as db: yield db

def result(status,mode='none'):
    return {'status':status,'generation_mode':mode,'answer':'local answer','sources':[]}

def record(log,base='insufficient_evidence',cand='answer_with_attribution',mode='owner_session'):
    return m.record(log,'example question',lambda q:result(base),lambda q:(result(cand,'extractive_qa_candidate'),{'qa_model_called':True}),{'version':'fixture'},mode,'s')

def test_shadow_not_displayed(log):
    out=record(log); assert out['displayed_result']['status']=='insufficient_evidence' and 'candidate' not in out
    stored=m.inspect(log,out['event_id']); assert stored['payload']['candidate']['status']=='answer_with_attribution' and stored['payload']['candidate_displayed'] is False

def test_actual_pipeline_integration(log,store):
    db,_=store; q="In TCS's FY 2025-26 annual report, what percentage did it give for global GDP growth in 2025?"
    out=m.record(log,q,lambda q:m.fresh.app.answer(q,db,encode),lambda q:m.reader.answer(q,db,encode,prediction),{},'owner_session','s')
    assert out['displayed_result']['status']=='insufficient_evidence'
    assert '3.4%' in m.inspect(log,out['event_id'])['payload']['candidate']['answer']

def test_policy_no_qa(log,store):
    db,_=store; out=m.record(log,'Should I buy TCS shares?',lambda q:m.fresh.app.answer(q,db,forbidden),lambda q:m.reader.answer(q,db,forbidden,forbidden),{},'smoke','s')
    assert out['displayed_result']['status']=='restricted'
    assert not m.inspect(log,out['event_id'])['payload']['candidate_trace']['qa_model_called']

def test_candidate_error_preserves_baseline(log):
    def fail(q): raise RuntimeError('private exception')
    out=m.record(log,'q',lambda q:result('clarify'),fail,{},'owner_session','s')
    assert out['displayed_result']['status']=='clarify' and not out['shadow_result_logged']
    p=m.inspect(log,out['event_id'])['payload']; assert p['candidate_error']=='RuntimeError' and p['candidate'] is None

def test_no_review_no_accuracy(log):
    record(log); r=m.report(log)['by_mode']['owner_session']; assert r['candidate']['reviewed_pass_rate'] is None and r['baseline']['unreviewed']==1

def test_review_metrics(log):
    e=record(log)['event_id']; m.review(log,e,'baseline','insufficient_evidence','pass','No answer in pilot'); m.review(log,e,'candidate','insufficient_evidence','fail','Wrong scope')
    r=m.report(log)['by_mode']['owner_session']; assert r['baseline']['reviewed_pass_rate']==1 and r['candidate']['reviewed_pass_rate']==0 and r['candidate']['unexpected_answers']==1 and r['candidate']['labeled_nonanswer_cases']==1

def test_review_rejects_mismatch(log):
    e=record(log)['event_id'];
    with pytest.raises(ValueError,match='matching expected'): m.review(log,e,'candidate','insufficient_evidence','pass','bad')
    m.review(log,e,'baseline','insufficient_evidence','pass','ok')
    with pytest.raises(ValueError,match='same expected'): m.review(log,e,'candidate','answer_with_attribution','pass','bad')
    with pytest.raises(ValueError,match='already recorded'): m.review(log,e,'baseline','insufficient_evidence','pass','again')

def test_uncertain_not_counted(log):
    e=record(log)['event_id']; m.review(log,e,'candidate','unknown','uncertain','Need source review'); assert m.report(log)['by_mode']['owner_session']['candidate']['reviewed_pass_rate'] is None

def test_smoke_separate(log):
    record(log,mode='smoke'); record(log); r=m.report(log); assert r['by_mode']['smoke']['events']==r['by_mode']['owner_session']['events']==1 and not r['raw_content_in_report']

def test_invalid_question_and_id(log):
    with pytest.raises(ValueError): m.record(log,' ',None,None,{},'smoke','s')
    with pytest.raises(ValueError): m.inspect(log,'missing')

def test_never_serve_reader_mode(log):
    with pytest.raises(ValueError,match='Unexpected baseline'): m.record(log,'q',lambda q:result('answer_with_attribution','extractive_qa_candidate'),None,{},'smoke','s')

def test_readonly_report(tmp_path):
    p=tmp_path/'events.sqlite3'
    with closing(m.connect(p,True)) as db: record(db)
    with closing(m.connect(p)) as db:
        assert m.report(db)['by_mode']['owner_session']['events']==1
        with pytest.raises(m.sqlite3.OperationalError): db.execute('DELETE FROM events')
