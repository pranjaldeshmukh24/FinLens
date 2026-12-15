import copy
from contextlib import closing
from src import evaluate_research_release as e
from test_compare_financial_pairs import packet
from test_prepare_comparison_review import fixture


def test_score_detects_wrong_values_and_citations(packet,monkeypatch):
    p,root=packet;_,a=e.m.calc.authorization(root,True,e.m.calc.ACK)
    # Synthetic fixture uses page 1; production reference pages stay pinned.
    monkeypatch.setattr(e,'REFS',{k:(*v[:5],1) for k,v in e.REFS.items()})
    r=e.m.pair_result(p,a,'P1','side_by_side')
    assert all(e.score(e.CASES[0],r,p).values())
    bad=copy.deepcopy(r);bad['comparison']['operands'][0]['value']='1'
    assert not e.score(e.CASES[0],bad,p)['operands']
    bad=copy.deepcopy(r);bad['sources']=bad['sources'][::-1]
    assert not e.score(e.CASES[0],bad,p)['citations']


def test_evaluate_isolated_sessions_and_failure_reporting(packet,tmp_path,monkeypatch):
    p,root=packet;_,a=e.m.calc.authorization(root,True,e.m.calc.ACK)
    monkeypatch.setattr(e,'REFS',{k:(*v[:5],1) for k,v in e.REFS.items()})
    def baseline(q):return {'status':'clarify','answer':'fixture clarification','sources':[],'generation_mode':'none'}
    def candidate(q):return ({'status':'clarify','answer':'hidden fixture','sources':[],'generation_mode':'none'}, {})
    with closing(e.m.shadow.connect(tmp_path/'evaluation.sqlite3',True)) as db:
        s=e.evaluate(root,p,a,baseline,candidate,{},db)
        assert db.execute('SELECT count(*) FROM research_turns').fetchone()[0]==25
    assert s['cases']==25 and s['checks'][-1]['passed']
    assert s['checks'][0]['passed'] and s['checks'][1]['passed']
    assert s['unexpected_answers']==0 and not s['all_checks_passed']
    assert s['failed_tests'] and not (root/e.m.DB).exists()
    assert not s['production_validated']


def test_nonanswer_must_not_include_evidence():
    r=e.m.nonanswer('restricted','fixture')
    assert all(e.score(e.CASES[11],r,{}).values())
    r['sources']=[{'source_path':'fake'}]
    assert not e.score(e.CASES[11],r,{})['no_evidence']
