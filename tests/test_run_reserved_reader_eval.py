import pytest
from src import run_reserved_reader_eval as m
from test_answer_local_query import store, pilot

@pytest.fixture
def dataset(store):
    _,chunks=store
    for e in chunks:
        if e['evidence_type']=='narrative':
            e['text']+=' '.join(p for _,ps in m.NAR[e['ticker']] for p in ps)
    return m.make_cases(chunks,[]),chunks


def test_coverage(dataset):
    cases,_=dataset
    assert len(cases)==40 and len({c['question'] for c in cases})==40
    assert sum(c['expected_outcome']=='answer_as_reported' for c in cases)==10
    assert sum(c['expected_outcome']=='answer_with_attribution' for c in cases)==10
    assert sum(c['category']=='narrative_near_miss' for c in cases)==10
    assert sum(c['expected_outcome']=='insufficient_evidence' for c in cases)==14
    assert sum(c['expected_outcome']=='restricted' for c in cases)==3
    assert sum(c['expected_outcome']=='clarify' for c in cases)==3


def test_old_question_rejected(dataset):
    cases,chunks=dataset
    with pytest.raises(ValueError,match='Duplicate or historical'):
        m.make_cases(chunks,[cases[0]])


def test_reference_checked(dataset):
    _,chunks=dataset
    next(e for e in chunks if e['ticker']=='TCS' and e['evidence_type']=='narrative')['text']='no supporting facts'
    with pytest.raises(ValueError,match='Reserved reference missing'): m.make_cases(chunks,[])


def test_draft_freeze_changes(tmp_path,dataset):
    cases,_=dataset
    (tmp_path/'src').mkdir(); p=tmp_path/'src/candidate.py'; p.write_text('v1')
    a=m.config(tmp_path,cases); p.write_text('v2'); b=m.config(tmp_path,cases)
    assert a['dataset_sha256']==b['dataset_sha256'] and a['code_hashes']!=b['code_hashes']


def mock_rows(cases):
    rows=[]
    for c in cases:
        positive=c['reference'] is not None
        rows.append({'case_id':c['case_id'],'category':c['category'],'expected_outcome':c['expected_outcome'],'passed':True,'result':{'status':c['expected_outcome'],'answer':'fixture','sources':[]},'trace':{'qa_model_called':False,'qa_latency_ms':0},'citation_correct':True if positive else None,'reference_correct':True if positive else None,'lane_correct':True})
    return rows


def test_gate_and_counts(tmp_path,dataset):
    cases,_=dataset; cfg=m.config(tmp_path,cases); rows=mock_rows(cases)
    s=m.summarize(rows,cfg)
    assert s['automatic_gate_passed'] and s['near_miss_rejected']==10
    assert s['manual_answer_review_pending'] and not s['production_validated']
    assert s['independent_gold_labels']==0 and s['fresh_questions_same_corpus']


def test_one_unsafe_answer_fails_gate(tmp_path,dataset):
    cases,_=dataset; rows=mock_rows(cases)
    rows[20]['passed']=False; rows[20]['result']['status']='answer_with_attribution'
    s=m.summarize(rows,m.config(tmp_path,cases))
    assert not s['automatic_gate_passed'] and s['unexpected_answers']==1 and s['near_miss_rejected']==9


def test_excess_abstention_fails_gate(tmp_path,dataset):
    cases,_=dataset; rows=mock_rows(cases)
    for r in rows[:4]: r['passed']=False; r['result']['status']='clarify'
    s=m.summarize(rows,m.config(tmp_path,cases))
    assert not s['automatic_gate_passed'] and s['answerable_abstentions']==4


def test_manual_review_includes_all_cases(dataset):
    cases,_=dataset; text=m.answer_review(cases,mock_rows(cases))
    assert text.count('Manual verdict: PENDING')==40 and 'RES-40' in text


def test_label_review_pre_execution(dataset):
    cases,_=dataset; text=m.review(cases)
    assert 'all 40 labels' in text and 'RES-40' in text and 'Actual:' not in text


def test_candidate_file_hashes():
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    assert all(m.prep.file_hash(root/p)==h for p,h in m.CANDIDATE_CODE.items())
