import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import extract_hul_other_v2 as v2
from test_extract_hul_other_statements import segment


def fixture(tmp_path, monkeypatch):
    m,r,s=segment()
    r[0]['cells']=[c for c in r[0]['cells'] if c['cell']!='C2']
    s['path']='data/raw/HINDUNILVR/2024-25/quarterly_results_excel/DEMO.xlsx'
    pdf=tmp_path/'data/raw/HINDUNILVR/2024-25/quarterly_results/DEMO.pdf'
    pdf.parent.mkdir(parents=True)
    pdf.write_bytes(b'synthetic PDF identity fixture')
    review={'xlsx_sha256':s['sha256'],'pdf_sha256':v2.digest(pdf),'pdf_pages':[5], 'method':'explicit_companion_pdf_header','note':'synthetic review','anchors':[('F8','- Demo','D8','10')]}
    monkeypatch.setattr(v2,'UNIT_REVIEWS',{('DEMO',m['sheet']):review})
    return m,r,s,pdf


def test_original_explicit_header_still_works():
    facts,_=v2.parse_sheet(*segment())
    assert facts and all('unit_evidence' not in f and not f['approved_for_ingestion'] for f in facts)


def test_review_bound_to_both_source_and_pdf(tmp_path,monkeypatch):
    m,r,s,pdf=fixture(tmp_path,monkeypatch)
    facts,_=v2.parse_sheet(m,r,s,tmp_path)
    assert all(f['unit_evidence']['method']=='explicit_companion_pdf_header' and f['status']=='candidate_pending_review' and not f['approved_for_ingestion'] for f in facts)
    pdf.write_bytes(b'changed')
    with pytest.raises(ValueError,match='checksum mismatch'):v2.parse_sheet(m,r,s,tmp_path)


def test_wrong_workbook_and_unreviewed_sheet_quarantined(tmp_path,monkeypatch):
    m,r,s,pdf=fixture(tmp_path,monkeypatch)
    with pytest.raises(ValueError,match='no matching'):v2.parse_sheet(m,r,dict(s,sha256='b'*64),tmp_path)
    with pytest.raises(ValueError,match='no matching'):v2.parse_sheet(m,r,dict(s,slot_id='OTHER'),tmp_path)


def test_changed_anchor_quarantined(tmp_path,monkeypatch):
    m,r,s,pdf=fixture(tmp_path,monkeypatch)
    next(c for c in r[0]['cells'] if c['cell']=='D8')['value']=11
    with pytest.raises(ValueError,match='anchor mismatch'):v2.parse_sheet(m,r,s,tmp_path)


def test_inferred_evidence_never_approved(tmp_path,monkeypatch):
    m,r,s,pdf=fixture(tmp_path,monkeypatch)
    v2.UNIT_REVIEWS[('DEMO',m['sheet'])]['method']='inferred_cross_statement_unit'
    facts,_=v2.parse_sheet(m,r,s,tmp_path)
    assert all(f['unit_evidence']['method']=='inferred_cross_statement_unit' and not f['approved_for_ingestion'] for f in facts)
