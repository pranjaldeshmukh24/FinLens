import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from prepare_corpus_review import make_queue, RIGHTS

def fixture():
    rows=[{'Slot ID':str(i),'Ticker':'DEMO','local_status':'missing'} for i in range(75)]
    rows[0].update(local_status='readable_pdf',sha256='abc',local_path='data/raw/demo.pdf',provenance_status='download_log_hash_match')
    return rows

def test_pending_even_when_hash_matches():
    result=make_queue(fixture()); assert len(result)==1
    assert result[0]['identity_review']=='pending'
    assert all(result[0][k]=='pending' for k in RIGHTS)

def test_duplicate_slots_rejected():
    rows=fixture(); rows[1]['Slot ID']='0'
    with pytest.raises(ValueError): make_queue(rows)

def test_missing_hash_rejected():
    rows=fixture(); rows[0]['sha256']=''
    with pytest.raises(ValueError): make_queue(rows)
