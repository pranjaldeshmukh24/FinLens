import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from recover_pdf_pilot import select_pilot, LOW_SLOTS, ENC_SLOT, text_screen, usable_screen, parse_tsv, recover_page
import pytest


def test_select_distinct_low_text_and_encoding():
    routes={s:{1:'low_text_review',2:'low_text_review',3:'extract_geometry'} for s in LOW_SLOTS}
    routes[ENC_SLOT]={i:'encoding_review' for i in range(1,21)}
    picked=select_pilot(routes)
    assert len(picked)==12 and len(set(picked))==12
    assert all(n==2 for _,n,_ in picked[:6])
    assert picked[6][1]==1 and picked[-1][1]==20


def test_selection_not_filled_by_irrelevant_pages():
    assert select_pilot({ENC_SLOT:{1:'extract_geometry'}})==[]


def test_screen_flags_bad_mapping():
    for text in ['','(cid:123)'*30,'\ufffd'*50,'\ue100'*50]: assert not usable_screen(text_screen(text))
    assert usable_screen(text_screen('Revenue from operations 12345. Profit before tax 345.'))


def test_tsv_preserves_values_and_coordinates():
    s='level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n5\t1\t1\t1\t1\t1\t10\t20\t30\t8\t72.5\t1,234\n'
    assert parse_tsv(s)==[{'text':'1,234','bbox_px':[10,20,40,28],'confidence':72.5,'block':1,'paragraph':1,'line':1,'word':1}]
    with pytest.raises(ValueError): parse_tsv(s.replace('72.5','102'))


def test_no_automatic_approval():
    class Text:
        def get_text_bounded(self): return 'Revenue from operations 12345. Profit before tax 345.'
        def close(self): pass
    class Page:
        def get_textpage(self): return Text()
    r=recover_page(Page(),'encoding_review')
    assert r['native']['screen_pass'] and r['ocr'] is None and r['verified_facts']==0
    assert r['status']=='pending_visual_validation'
