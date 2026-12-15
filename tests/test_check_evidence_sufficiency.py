from copy import deepcopy
from src import check_evidence_sufficiency as m

Q='According to Maruti’s FY 2024-25 annual report, how many sales outlets and service touchpoints did it add?'
TEXT='During the year, it expanded by adding 23 sales outlets and 48 service touchpoints.'

def candidate(text=TEXT, score=.8):
    e={k:False for k in m.prep.FLAGS}
    e.update(ticker='MARUTI',financial_year='2024-25',chunk_kind='narrative_passage',approved_for_local_retrieval=True,verified_fact=False,allowed_mode='attributed_company_commentary_only',basis='company_commentary',chunk_id='synthetic-chunk',source_path='fictional.pdf',source_sha256='synthetic-digest',locator={'pdf_page':1},text=text)
    return {'evidence':e,'cosine_similarity':score}

def test_exact_spans():
    r=m.check(Q,[candidate()]); assert r['status']=='supported_by_pilot_rule'
    s=r['supporting_spans'][0]; assert s['text']==TEXT[s['start']:s['end']] and '23' in s['text'] and '48' in s['text']

def test_off_topic_high_score():
    assert m.check('According to Maruti’s FY 2024-25 annual report, what was the CEO’s exact total compensation in INR?',[candidate(score=.99)])['status']=='insufficient_evidence'

def test_missing_part():
    assert m.check(Q,[candidate('adding 23 sales outlets')])['reason']=='missing_or_ambiguous_source_span'

def test_wrong_company():
    c=candidate(); c['evidence']['ticker']='TCS'; assert m.check(Q,[c])['reason']=='metadata_or_permission_mismatch'

def test_wrong_year():
    c=candidate(); c['evidence']['financial_year']='2023-24'; assert m.check(Q,[c])['reason']=='metadata_or_permission_mismatch'

def test_unapproved():
    c=candidate(); c['evidence']['approved_for_local_retrieval']=False; assert m.check(Q,[c])['reason']=='metadata_or_permission_mismatch'

def test_restricted_permission():
    c=candidate(); c['evidence']['calculation_allowed']=True; assert m.check(Q,[c])['reason']=='restricted_permission_mismatch'

def test_low_score():
    assert m.check(Q,[candidate(score=.5)])['reason']=='below_frozen_threshold'

def test_exact_threshold():
    assert m.check(Q,[candidate(score=m.freeze.THRESHOLD)])['status']=='supported_by_pilot_rule'

def test_no_candidate():
    assert m.check(Q,[])['reason']=='no_candidate'

def test_compound_request():
    assert m.check(Q+' Also give its CEO compensation?',[candidate()])['status']=='insufficient_evidence'

def test_conflicting_spans():
    assert m.check(Q,[candidate(TEXT+' '+TEXT.replace('23','24'))])['reason']=='missing_or_ambiguous_source_span'

def test_nonfinite_score():
    assert m.check(Q,[candidate(score=float('nan'))])['reason']=='invalid_score'

def test_replay_labels_do_not_enter_decision():
    c=candidate(); e=c['evidence']; cid=e['chunk_id']; case=dict(case_id='test',split='development',lane='narrative',category='narrative_answerable',expected_outcome='answer_with_attribution',question=Q,expected_chunk_ids=[cid],expected_source={k:e[k] for k in ('source_path','source_sha256','locator')},reference_answer={'supporting_phrase':'23 sales outlets and 48 service touchpoints'})
    rec={k:case[k] for k in ('case_id','lane','category','expected_outcome','expected_chunk_ids')}; rec.update(returned_chunk_ids=[cid],scores=[.8],top_score=.8)
    a=m.replay([case],[rec],[e])[0]; assert a['passed']
    case=deepcopy(case); case['reference_answer']['supporting_phrase']='unrelated'; b=m.replay([case],[rec],[e])[0]
    assert a['decision']==b['decision'] and not b['passed']
