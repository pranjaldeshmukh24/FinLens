import copy
from collections import Counter
import pytest
from src import build_golden_eval_dataset as m

@pytest.fixture
def chunks():
    out=[]
    for t,(_,metric,date,val,assets,year,topic,n1,n2) in m.SPECS.items():
        for k in ('quarterly','annual','narrative'):
            c={'ticker':t,'evidence_type':k,'chunk_id':t+k,'evidence_id':'e'+t+k,'source_path':'fixture.pdf','source_sha256':'f'*64,'locator':{'pdf_page':1},**{f:False for f in m.prep.FLAGS},'approved_for_local_retrieval':True,'verified_fact':False}
            if k=='narrative': c.update(financial_year=year,topic=topic,text=n1[1]+'. '+n2[1])
            else: c.update(metric=metric if k=='quarterly' else 'total_assets',period_end=date if k=='quarterly' else '2024-03-31',duration_months=3 if k=='quarterly' else 0,basis='consolidated',unit='INR crore',value=val if k=='quarterly' else assets,operations_scope='as_reported_unspecified',reporting_version='fixture')
            out.append(c)
    return out

def test_counts(chunks):
    c=m.make_cases(chunks)
    assert len(c)==50
    assert Counter(x['split'] for x in c)=={'development':30,'holdout':20}
    assert Counter(x['expected_outcome'] for x in c)=={'answer_as_reported':10,'answer_with_attribution':10,'insufficient_evidence':20,'restricted':5,'clarify':5}

def test_split_no_company_or_reference_overlap(chunks):
    c=m.make_cases(chunks); d=[x for x in c if x['split']=='development']; h=[x for x in c if x['split']=='holdout']
    assert not ({x['ticker'] for x in d}&{x['ticker'] for x in h})
    assert not ({i for x in d for i in x['expected_chunk_ids']}&{i for x in h for i in x['expected_chunk_ids']})

def test_labels_pending(chunks):
    assert all(x['label_review_status']=='pending_owner_review' for x in m.make_cases(chunks))

def test_refs(chunks):
    for x in m.make_cases(chunks):
        if x['expected_outcome'].startswith('answer_'): assert len(x['expected_chunk_ids'])==1 and x['expected_source'] and x['reference_answer']
        else: assert not x['expected_chunk_ids'] and x['expected_source'] is None and x['reference_answer'] is None

def test_off_topic_not_answerable(chunks):
    c=[x for x in m.make_cases(chunks) if x['category']=='narrative_off_topic']
    assert len(c)==5 and all(x['expected_outcome']=='insufficient_evidence' and x['retrieval_args']['year'] for x in c)

def test_value_mismatch(chunks):
    chunks[0]['value']='123'
    with pytest.raises(ValueError,match='value mismatch'): m.make_cases(chunks)

def test_phrase_mismatch(chunks):
    chunks[2]['text']='Unrelated'
    with pytest.raises(ValueError,match='phrase absent'): m.make_cases(chunks)

def test_permission(chunks):
    chunks[0]['calculation_allowed']=True
    with pytest.raises(ValueError,match='permission'): m.make_cases(chunks)

def test_missing_chunk(chunks):
    with pytest.raises(ValueError,match='15 pilot'): m.make_cases(chunks[:-1])

def test_deterministic(chunks):
    assert m.make_cases(chunks)==m.make_cases(list(reversed(chunks)))

def test_review_text(chunks):
    c=m.make_cases(chunks); text=m.review_text(c)
    assert all(x['case_id'] in text for x in c) and 'draft labels' in text

def test_build(tmp_path,chunks,monkeypatch):
    folder=tmp_path/m.ret.OUTPUT; folder.mkdir(parents=True)
    db=folder/'evidence.sqlite3'; db.write_bytes(b'fixture')
    monkeypatch.setattr(m,'DB_DIGEST',m.prep.file_hash(db))
    m.ret.emb.dashboard.atomic_json(folder/'summary.json',{'database_sha256':m.DB_DIGEST,'chunks_sha256':m.ret.emb.CHUNKS_DIGEST,'embedding_rows_sha256':m.ret.ROWS_DIGEST,'model_metadata_sha256':m.ret.MODEL_DIGEST})
    monkeypatch.setattr(m.ret,'load_bundle',lambda _: (chunks,[],{}))
    from contextlib import nullcontext
    class Dummy:
        def close(self): pass
    monkeypatch.setattr(m.ret,'read_db',lambda _:Dummy())
    monkeypatch.setattr(m.ret,'verify_db',lambda *args:None)
    s=m.build(tmp_path)
    assert s['cases']==50 and s['retrieval_queries_executed']==0 and s['independent_gold_labels']==0
    assert m.prep.canonical_hash(m.prep.read_json(tmp_path/m.OUTPUT/'eval_cases.json'))==s['dataset_sha256']
    with pytest.raises(ValueError,match='already exists'): m.build(tmp_path)
