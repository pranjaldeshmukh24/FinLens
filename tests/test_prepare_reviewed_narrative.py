import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from prepare_reviewed_narrative import digest, normalize, checked_source, checked_passage, inspect_packet, VERSION


def fixture():
    text='A complete passage.'
    c={'candidate_id':'id','slot_id':'TCS-2024-25-FY-AR','pdf_page':2,'source_sha256':'abc','text':text,'text_sha256':digest(text.encode())}
    e={**{k:c[k] for k in ('candidate_id','slot_id','pdf_page','source_sha256','text_sha256')},'method':'reviewed_text_slice','start':0,'end':len(text),'characters':len(text),'passage_sha256':digest(text.encode())}
    return e,c


def test_normalize():
    assert normalize(' a\r\n b\t')=='a b'


def test_slice():
    e,c=fixture(); assert checked_passage(e,c,None)==c['text']


def test_changed_candidate():
    e,c=fixture(); c['text']+='!'
    with pytest.raises(ValueError,match='Candidate text hash'): checked_passage(e,c,None)


def test_changed_slice():
    e,c=fixture(); e['end']-=1
    with pytest.raises(ValueError,match='Reviewed passage differs'): checked_passage(e,c,None)


def test_source_hash(tmp_path):
    p=tmp_path/'a'; p.write_bytes(b'a')
    assert checked_source(tmp_path,'a',digest(b'a'))==p
    with pytest.raises(ValueError,match='Original source hash mismatch'): checked_source(tmp_path,'a',digest(b'b'))


def test_source_escape(tmp_path):
    with pytest.raises(ValueError,match='unsafe'): checked_source(tmp_path,'../a','a')


def test_packet_hash(tmp_path):
    p=tmp_path/'a.zip'; p.write_bytes(b'a')
    with pytest.raises(ValueError,match='Review packet hash mismatch'): inspect_packet(p,{'version':VERSION,'packet_sha256':digest(b'b')})


def test_crop():
    class Page:
        width=100; height=100
        def crop(self,b): return self
        def extract_text(self): return ' A complete\n passage. '
    e,c=fixture(); e.update(method='pdfplumber_crop',bbox=[1,1,99,99]); assert checked_passage(e,c,Page())==c['text']
    e['bbox']=[1,1,101,99]
    with pytest.raises(ValueError,match='Invalid crop'): checked_passage(e,c,Page())
