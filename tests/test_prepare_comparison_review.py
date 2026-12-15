import copy
import pytest
from src import prepare_comparison_review as m

@pytest.fixture
def fixture():
    rows=[]; candidates={}; chunks=[]
    for i,(k,(ticker,metric,date,duration)) in enumerate(m.SPECS.items(),1):
        r={'evidence_id':f'{i:064x}','ticker':ticker,'metric':metric,'period_end':date,'duration_months':duration,'period_kind':'duration' if duration else 'point_in_time','basis':'consolidated','evidence_type':'annual','review_status':m.prep.ELIGIBLE,'hold_reasons':[],'unit':'INR crore','reporting_version':'original_annual_current_column','operations_scope':'as_reported_scope_review_pending','source_path':f'data/raw/{ticker}/{date}.pdf','locator':{'format':'pdf','pdf_page':1},**{f:False for f in m.prep.FLAGS}}
        c={**r,'value':'123.4','source_record':{'source_label':'Total <assets>','original_value':'123.4','original_unit':'INR crore'}}
        rows.append(r); candidates[r['evidence_id']]=c
        if k.startswith('A'):chunks.append({**c,'chunk_id':f'{100+i:064x}','approved_for_local_retrieval':True,'candidate_sha256':m.prep.canonical_hash(c)})
    return rows,candidates,chunks

def test_select(fixture,tmp_path):
    p=m.select(*fixture);s=m.summary(p)
    assert s['records']==6 and s['prior_local_retrieval_records']==2 and s['new_unapproved_records']==4 and s['source_reports']==4
    assert s['pairs']==4 and s['pending_pairs']==4 and not s['comparison_authorized']
    h=m.html(tmp_path,p);assert 'Total &lt;assets&gt;' in h and '#page=1' in h
    assert '123.4' not in str(s)

@pytest.mark.parametrize('bad',['held','duplicate','changed_candidate','bad_value','old_permission','wrong_unit','missing_original'])
def test_reject(fixture,bad):
    q,c,ch=fixture; eid=q[2]['evidence_id']
    if bad=='held':q[2]['review_status']=m.prep.HELD
    if bad=='duplicate':q.append(copy.deepcopy(q[2]))
    if bad=='changed_candidate':c[eid]['period_end']='2020-03-31'
    if bad=='bad_value':c[eid]['value']='NaN'
    if bad=='old_permission':ch[0]['calculation_allowed']=True
    if bad=='wrong_unit':q[2]['unit']='USD'
    if bad=='missing_original':del c[eid]['source_record']['original_unit']
    with pytest.raises(ValueError):m.select(*fixture)

def test_decisions_never_grant(fixture):
    p=m.select(*fixture);d=m.decision('P1','pass','Checked original filings p1, scope confirmed')
    assert not d['permissions_granted'];s=m.summary(p,[d]);assert s['ready_for_authorization_review']==1 and not s['calculation_authorized']
    with pytest.raises(ValueError):m.decision('P2','pass','')

def test_prepare_resume(fixture,tmp_path,monkeypatch):
    p=m.select(*fixture);monkeypatch.setattr(m,'load',lambda root:p)
    (tmp_path/m.OUT.parent).mkdir(parents=True)
    assert m.prepare(tmp_path)==m.prepare(tmp_path)
    answers=iter(['pass','Pages 1 and 2, scope checked','quit'])
    monkeypatch.setattr('builtins.input',lambda prompt:next(answers))
    assert m.review(tmp_path)['ready_for_authorization_review']==1
    answers=iter(['hold','Scope uncertain','quit'])
    monkeypatch.setattr('builtins.input',lambda prompt:next(answers))
    s=m.review(tmp_path);assert s['pair_decisions']=={'P1':'source_and_scope_match_reported','P2':'held_by_owner'} and s['pending_pairs']==2
