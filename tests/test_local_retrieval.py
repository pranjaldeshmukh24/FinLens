import copy
import pytest
from contextlib import closing
from src import local_retrieval as m
from test_build_local_embeddings import dataset, Tokenizer, Encoder
from test_build_local_chunks import approved

@pytest.fixture
def bundle(dataset,monkeypatch):
    chunks,_,info=dataset
    info.update(normalized=True,query_prefix=m.emb.QUERY_PREFIX)
    rows,summary=m.emb.generate(chunks,Tokenizer(),Encoder(),info)
    monkeypatch.setattr(m,'MODEL_DIGEST',m.prep.canonical_hash(info))
    monkeypatch.setattr(m,'ROWS_DIGEST',m.prep.canonical_hash(rows))
    return chunks,rows,info,summary

@pytest.fixture
def store(tmp_path,bundle):
    path=tmp_path/'test.sqlite3'; m.write_db(path,*bundle[:2]); return path

def test_validate(bundle):
    m.validate_bundle(*bundle)

def test_changed_vector(bundle):
    chunks,rows,info,s=copy.deepcopy(bundle); rows[0]['vector'][0]=2
    with pytest.raises(ValueError,match='digest'): m.validate_bundle(chunks,rows,info,s)

def test_changed_summary(bundle):
    chunks,rows,info,s=copy.deepcopy(bundle); s['approved_for_ingestion']=1
    with pytest.raises(ValueError,match='summary'): m.validate_bundle(chunks,rows,info,s)

def test_database_readback(store,bundle):
    with closing(m.read_db(store)) as db: m.verify_db(db,*bundle[:2])

def test_financial_match(store,bundle):
    with closing(m.read_db(store)) as db:
        for c in bundle[0]:
            if c['chunk_kind']=='structured_financial_record':
                result=m.financial(db,*(c[k] for k in m.FIN_FIELDS))
                assert result['status']=='exact_match' and result['evidence']==[c]

def test_wrong_period_and_scope(store):
    with closing(m.read_db(store)) as db:
        assert m.financial(db,'TCS','total_assets','2000-01-01',0,'consolidated','annual')['status']=='insufficient_evidence'
        assert m.financial(db,'TCS','total_assets','2024-03-31',0,'consolidated','annual',scope='wrong')['status']=='insufficient_evidence'

def test_narrative_filter(store,bundle):
    with closing(m.read_db(store)) as db:
        r=m.narrative(db,bundle[1][0]['vector'],'TCS',3,'2023-24')
        assert r['status']=='retrieval_candidates_only' and not r['threshold_calibrated']
        assert len(r['candidates'])==1 and r['candidates'][0]['evidence']['ticker']=='TCS'
        assert r['candidates'][0]['cosine_similarity']==pytest.approx(1)
        assert m.narrative(db,bundle[1][0]['vector'],'TCS',3,'1900-01')['status']=='insufficient_evidence'

def test_query_limit():
    with pytest.raises(ValueError,match='token limit'): m.encode_query('topic',Tokenizer(513),Encoder())

def test_query_prefix():
    encoder=Encoder(); v=m.encode_query('topic',Tokenizer(),encoder)
    assert encoder.calls==[[m.emb.QUERY_PREFIX+'topic']] and len(v)==384

def test_invalid_vector():
    with pytest.raises(ValueError,match='normalized'): m.validate_vector([0.]*384)

def test_tampered_database(store,bundle):
    import sqlite3
    with closing(sqlite3.connect(store)) as db,db: db.execute("UPDATE chunks SET metric='changed'")
    with closing(m.read_db(store)) as db:
        with pytest.raises(ValueError,match='Database chunks'): m.verify_db(db,*bundle[:2])

def test_build(tmp_path,bundle,monkeypatch):
    (tmp_path/m.OUTPUT.parent).mkdir(parents=True)
    monkeypatch.setattr(m,'load_bundle',lambda root:bundle[:3])
    s=m.build(tmp_path)
    assert s['exact_lookup_round_trips_passed']==10 and s['vector_self_lookup_round_trips_passed']==5
    assert s['approved_for_ingestion']==0 and s['vector_records_written']==5
    with pytest.raises(ValueError,match='already exists'): m.build(tmp_path)
