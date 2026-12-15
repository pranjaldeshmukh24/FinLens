import pytest
from src import pilot_review_dashboard as m


def packet_fixture(root):
    path = root/'data/raw/demo.pdf'
    path.parent.mkdir(parents=True)
    path.write_bytes(b'demo fixture')
    row = {'metadata':{'evidence_id':'a'*64,'source_sha256':m.prep.file_hash(path),'source_path':'data/raw/demo.pdf','ticker':'DEMO','evidence_type':'annual'},'candidate_sha256':'c'*64}
    return [row]


def test_legacy_not_reused(tmp_path):
    packet = packet_fixture(tmp_path)
    old = tmp_path/m.prep.OUTPUT/'pilot_decisions_v1'
    old.mkdir(parents=True)
    (old/'decisions.json').write_text('legacy test')
    assert m.read_state(tmp_path,packet)['decisions'] == []
    m.save_decision(tmp_path,packet,packet[0],'p','verified',True)
    assert (old/'decisions.json').read_text() == 'legacy test'


def test_pass_confirmation_required(tmp_path):
    p = packet_fixture(tmp_path)
    with pytest.raises(ValueError,match='Confirm'):
        m.save_decision(tmp_path,p,p[0],'p','')


def test_save_resume_and_summary(tmp_path):
    p = packet_fixture(tmp_path)
    m.save_decision(tmp_path,p,p[0],'p','',True)
    state = m.read_state(tmp_path,p)
    s = m.prep.read_json(tmp_path/m.OUTPUT/'summary.json')
    assert state['decisions'][0]['source_checked_confirmation'] is True
    assert s['review_complete'] and s['source_match_reported']==1 and s['pending']==0
    assert s['approved_for_local_retrieval']==s['verified_facts']==0
    assert all(state['decisions'][0][k] is False for k in m.prep.FLAGS)
    with pytest.raises(ValueError,match='already'):
        m.save_decision(tmp_path,p,p[0],'s','')


def test_hold_requires_note(tmp_path):
    p = packet_fixture(tmp_path)
    with pytest.raises(ValueError,match='reason'):
        m.save_decision(tmp_path,p,p[0],'h',' ')
    assert m.read_state(tmp_path,p)['decisions']==[]


def test_source_change_blocks_pass(tmp_path):
    p = packet_fixture(tmp_path)
    (tmp_path/'data/raw/demo.pdf').write_bytes(b'changed')
    with pytest.raises(ValueError,match='changed'):
        m.save_decision(tmp_path,p,p[0],'p','',True)


def test_packet_change_blocks_resume(tmp_path):
    p = packet_fixture(tmp_path)
    m.save_decision(tmp_path,p,p[0],'s','')
    p[0]['candidate_sha256']='d'*64
    with pytest.raises(ValueError,match='does not match'):
        m.read_state(tmp_path,p)


def test_pdf_page_render(tmp_path):
    import fitz
    path=tmp_path/'test.pdf'
    with fitz.open() as doc:
        doc.new_page().insert_text((50,50),'first')
        doc.new_page().insert_text((50,50),'second')
        doc.save(str(path))
    assert m.pdf_image(path,1).startswith(b'\x89PNG')
    assert m.pdf_image(path,1)!=m.pdf_image(path,2)
    with pytest.raises(ValueError): m.pdf_image(path,0)


def test_workbook_context(tmp_path):
    from openpyxl import Workbook
    book=Workbook(); ws=book.active; ws.title='SEBI Consolidated'
    ws['C10']='Consolidated financial results';ws['C49']=2556;ws['E49']='PROFIT FOR THE PERIOD'
    path=tmp_path/'test.xlsx';book.save(path)
    result=m.sheet_context(path,{'sheet':ws.title,'value_cell':'C49','label_cell':'E49'})
    assert result['cells']=={'C49':2556,'E49':'PROFIT FOR THE PERIOD'}
    assert any(r['Row']==49 and r['C']=='2556' for r in result['target'])
