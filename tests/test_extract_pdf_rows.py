import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from extract_pdf_rows import group_rows, route, token_kind, extract_page


def word(t,x,y=20,w=15):
    return {'text':t,'x0':x,'x1':x+w,'top':y,'bottom':y+10}


def test_indian_and_international_numbers():
    assert all(token_kind(s)=='number_candidate' for s in ['1,23,456','267,021','(123.4)','−22','0'])
    assert token_kind('2S,889')=='mixed_or_unparsed'
    assert token_kind('—')=='dash_uninterpreted'


def test_preserve_center_label():
    rows=group_rows([word('100',10),word('Revenue',70),word('200',160)])
    assert rows[0]['numeric_row_candidate']
    assert rows[0]['number_token_indices']==[0,2]
    assert rows[0]['raw_line']=='100 Revenue 200'


def test_split_fragments_never_join():
    r=group_rows([word('Revenue',10),word('1',100,w=4),word('6,296',105)])[0]
    assert r['number_token_indices']==[1,2]
    assert 'adjacent_numeric_fragments_review' in r['flags']
    assert '16296' not in r['raw_line']


def test_no_cross_line_merging():
    assert len(group_rows([word('first',10),word('second',20,30)]))==2


def test_routing_priority():
    assert route({'kind':'pdf_page','flags':['financial_statement_candidate','possible_encoding_problem','low_text_visual_review']})=='low_text_review'
    assert route({'kind':'pdf_page','flags':['financial_statement_candidate','possible_encoding_problem']})=='encoding_review'
    assert route({'kind':'pdf_page','flags':[]})=='not_selected_by_screening'
    assert route({'kind':'pdf_page_error'})=='raw_page_error_review'


def test_skipped_page_does_not_extract():
    p=extract_page(None,{'kind':'pdf_page','pdf_page':7,'flags':['low_text_visual_review']})
    assert p['rows']==[] and p['pdf_page']==7
    assert p['status']=='pending_review'
