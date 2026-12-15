import json
from src import experiment_narrative_sufficiency as m
Q="According to TCS's FY 2025-26 annual report, what was world GDP growth in 2025?"

def candidate(score=.8,**extra):
    e={**{k:False for k in m.prep.FLAGS},'approved_for_local_retrieval':True,'verified_fact':False,'allowed_mode':'attributed_company_commentary_only','chunk_kind':'narrative_passage','ticker':'TCS','financial_year':'2025-26','basis':'company_commentary','chunk_id':'id','source_path':'local.pdf','source_sha256':'hash','locator':{'pdf_page':53},'text':'The world GDP grew at 3.4% in 2025. Technology spending faced scrutiny.',**extra}
    return [{'cosine_similarity':score,'evidence':e}]

def fail(*_): raise AssertionError('model must not be called')

def test_sentences_offsets():
    text=' GDP grew at 3.4%.  Technology spending fell. '
    s=m.sentences(text); assert len(s)==2 and all(text[x['start']:x['end']]==x['text'] for x in s)

def test_parse_fences(): assert m.parse_ids('```json\n[1,2]\n```',2)==[1,2]

def test_parse_invalid():
    for raw in ('[true]','[0]','[3]','[1,1]','[2,1]','{"id":1}','["1"]','[1] extra'): assert m.parse_ids(raw,2) is None

def test_no_candidate(): assert m.select(Q,[],fail)['gate_reason']=='no_candidate'

def test_below_threshold(): assert m.select(Q,candidate(.1),fail)['gate_reason']=='below_frozen_threshold'

def test_wrong_metadata(): assert m.select(Q,candidate(financial_year='2024-25'),fail)['gate_reason']=='metadata_or_permission_mismatch'

def test_policy_no_model(): assert m.select('Should I buy TCS shares?',candidate(),fail)['gate_reason']=='not_narrative_route'

def test_selection_exact_source():
    r=m.select(Q,candidate(),lambda *_:'[1]'); assert r['selected_spans'][0]['text']=='The world GDP grew at 3.4% in 2025.' and r['source']['locator']=={'pdf_page':53}

def test_model_abstain_invalid():
    assert m.select(Q,candidate(),lambda *_:'[]')['model_status']=='model_abstained'
    assert not m.select(Q,candidate(),lambda *_:'[99]')['selected_spans']

def test_score_positive_and_negative():
    r=m.select(Q,candidate(),lambda *_:'[1]'); c={'expected_outcome':'answer_with_attribution','expected_chunk_id':'id','expected_source':r['source'],'reference':{'required_phrases':['3.4% in 2025']}}
    assert m.score(c,r)['passed']; assert not m.score({**c,'reference':{'required_phrases':['missing']}},r)['passed']; assert m.score({**c,'expected_outcome':'insufficient_evidence'},r)['negative_selected']
