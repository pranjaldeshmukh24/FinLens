import sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from embed_chunks import embed_variant, MODEL

class FakeModel:
    max_seq_length=512
    def get_sentence_embedding_dimension(self): return 384
    def tokenizer(self,*args,**kwargs): return {'input_ids':[1,2,3]}
    def encode(self,texts,**kwargs):
        v=np.zeros((len(texts),384)); v[:,0]=1; return v

def chunk():
    return {'chunk_id':'test','strategy':'fixed_size','tokenizer':MODEL,'quality_status':'sample_verified_local',
            'rights_status':'pending_review','cloud_ingestion_allowed':False,'text':'synthetic','source_refs':[{'fact_id':'test'}],
            'token_count_including_special':3}

def test_valid():
    records,stats=embed_variant(FakeModel(),[chunk()],'fixed_size')
    assert stats['shape']==[1,384] and records[0]['chunk_id']=='test'
    assert records[0]['cloud_ingestion_allowed'] is False

def test_token_mismatch():
    with pytest.raises(ValueError): embed_variant(FakeModel(),[{**chunk(),'token_count_including_special':4}],'fixed_size')

def test_bad_norm():
    m=FakeModel(); m.encode=lambda *args,**kwargs: np.zeros((1,384))
    with pytest.raises(ValueError): embed_variant(m,[chunk()],'fixed_size')

def test_duplicate():
    with pytest.raises(ValueError): embed_variant(FakeModel(),[chunk(),chunk()],'fixed_size')
