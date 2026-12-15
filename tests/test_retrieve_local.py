import sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from retrieve_local import rank, DIM

def sample():
    vectors=np.zeros((3,DIM),dtype=np.float32)
    vectors[0,0]=1; vectors[1,1]=1; vectors[2,0]=-1
    records=[{'chunk_id':str(i),'text':'synthetic evidence','token_count_including_special':5,
              'source_refs':[{'ticker':ticker}],'complete_fact_ids':[str(i)],'partial_fact_ids':[]}
             for i,ticker in enumerate(['TCS','HINDUNILVR','TCS'])]
    return records,vectors,vectors[0]

def test_rank_order():
    r,v,q=sample(); assert [x['chunk_id'] for x in rank(r,v,q,3)]==['0','1','2']

def test_filter_and_cap():
    r,v,q=sample(); assert [x['chunk_id'] for x in rank(r,v,q,5,'TCS')]==['0','2']
    assert rank(r,v,q,5,'MARUTI')==[]
    assert len(rank(r,v,q,1))==1

def test_invalid_query():
    r,v,q=sample()
    with pytest.raises(ValueError): rank(r,v,q*2)
    with pytest.raises(ValueError): rank(r,v,q,0)

def test_tie():
    r,v,q=sample(); v[1]=v[0]; assert [x['chunk_id'] for x in rank(r,v,q,2)]==['0','1']
