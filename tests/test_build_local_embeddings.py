import copy
import hashlib
import numpy as np
import pytest
from src import build_local_embeddings as m
from test_build_local_chunks import approved

class Tokenizer:
    def __init__(self,n=50): self.n=n
    def __call__(self,text,**kw):
        assert kw=={'add_special_tokens':True,'truncation':False}
        return {'input_ids':[1]*self.n}

class Encoder:
    def __init__(self,mode='ok'): self.mode=mode; self.calls=[]
    def encode(self,texts,**kw):
        self.calls.append(texts)
        assert kw['normalize_embeddings'] and kw['prompt']==''
        a=np.zeros((len(texts),m.DIM),dtype=np.float32); a[:,0]=1
        if self.mode=='bad_shape': a=a[:,:10]
        if self.mode=='nan': a[0,0]=np.nan
        if self.mode=='norm': a[0,0]=2
        return a

@pytest.fixture
def dataset(approved,monkeypatch):
    chunks,summary=m.chunking.make_chunks(approved[0],approved[3])
    monkeypatch.setattr(m,'CHUNKS_DIGEST',m.prep.canonical_hash(chunks))
    info={'model_id':m.MODEL,'revision':m.REVISION,'dimension':m.DIM,'max_input_tokens':m.LIMIT}
    return chunks,summary,info

def test_select_only_narrative(dataset):
    rows=m.select_narratives(dataset[0]); assert len(rows)==5
    assert {r['ticker'] for r in rows}==m.approval.COMPANIES

def test_generate(dataset):
    chunks,_,info=dataset; encoder=Encoder()
    rows,s=m.generate(chunks,Tokenizer(),encoder,info)
    assert encoder.calls==[[c['text'] for c in chunks if c['chunk_kind']=='narrative_passage']]
    assert len(rows)==5 and all(len(r['vector'])==384 for r in rows)
    assert s['embedding_rows_sha256']==m.prep.canonical_hash(rows)
    assert s['structured_chunks_not_embedded']==10 and s['vector_records_written']==0
    assert s['tokens_by_company']=={c:50 for c in m.approval.COMPANIES}
    assert all(r['embedding_id']==m.prep.canonical_hash({k:v for k,v in r.items() if k!='embedding_id'}) for r in rows)

def test_permission_preservation(dataset):
    rows,s=m.generate(dataset[0],Tokenizer(),Encoder(),dataset[2])
    assert s['verified_facts']==s['approved_for_ingestion']==s['calculation_allowed']==0
    assert all(r['approved_for_local_retrieval'] is True and r['verified_fact'] is False and all(r[k] is False for k in m.prep.FLAGS if k!='approved_for_local_retrieval') for r in rows)

def test_no_truncation(dataset):
    enc=Encoder()
    with pytest.raises(ValueError,match='token limit'): m.generate(dataset[0],Tokenizer(513),enc,dataset[2])
    assert enc.calls==[]

def test_maximum_limit(dataset):
    assert m.generate(dataset[0],Tokenizer(512),Encoder(),dataset[2])[1]['max_input_tokens']==512

@pytest.mark.parametrize('mode,error',[('bad_shape','shape'),('nan','Nonfinite'),('norm','unit-normalized')])
def test_bad_vectors(dataset,mode,error):
    with pytest.raises(ValueError,match=error): m.generate(dataset[0],Tokenizer(),Encoder(mode),dataset[2])

def test_changed_chunks(dataset):
    c=copy.deepcopy(dataset[0]); c[0]['text']='changed'
    with pytest.raises(ValueError,match='snapshot'): m.select_narratives(c)

def test_restricted_even_if_rehashed(dataset,monkeypatch):
    c=copy.deepcopy(dataset[0]); c[0]['calculation_allowed']=True
    c[0]['chunk_id']=m.prep.canonical_hash({k:v for k,v in c[0].items() if k!='chunk_id'})
    monkeypatch.setattr(m,'CHUNKS_DIGEST',m.prep.canonical_hash(c))
    with pytest.raises(ValueError,match='restricted'): m.select_narratives(c)

def test_build_no_overwrite(dataset,tmp_path,monkeypatch):
    (tmp_path/m.dashboard.OUTPUT).mkdir(parents=True)
    monkeypatch.setattr(m,'load_chunks',lambda root:dataset[0])
    monkeypatch.setattr(m,'offline_model',lambda:(Tokenizer(),Encoder(),dataset[2]))
    s=m.build(tmp_path)
    assert s==m.prep.read_json(tmp_path/m.OUTPUT/'summary.json')
    assert len(m.prep.read_json(tmp_path/m.OUTPUT/'embeddings.json'))==5
    with pytest.raises(ValueError,match='already exists'): m.build(tmp_path)

def test_network_guard():
    with pytest.raises(RuntimeError,match='Network access blocked'): m.block_network('socket.connect',())
