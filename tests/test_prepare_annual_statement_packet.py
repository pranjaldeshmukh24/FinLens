import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from prepare_annual_statement_packet import select_pages, expected_source, export_report, sha256, pdfium


def rec():
    return {'slot_id':'TCS-2023-24-FY-AR','source_path':'data/raw/TCS/2023-24/annual_reports/TCS-2023-24-FY-AR.pdf','pages':6,'review_candidates':{k:[] for k in ('income_statement','balance_sheet','cash_flow','changes_in_equity')},'missing_candidate_categories':[]}


def test_boundaries_and_dedup():
    r=rec(); r['review_candidates']['income_statement']=[{'pdf_page':1,'basis_hint':'consolidated_candidate'}]; r['review_candidates']['balance_sheet']=[{'pdf_page':2,'basis_hint':'consolidated_candidate'}]
    assert list(select_pages(r)) == [1,2,3]
    assert len(select_pages(r)[2]) > 1


def test_consolidated_preference():
    r=rec(); r['review_candidates']['cash_flow']=[{'pdf_page':1,'basis_hint':'standalone_candidate'},{'pdf_page':5,'basis_hint':'consolidated_candidate'}]
    assert list(select_pages(r)) == [4,5,6]


def test_invalid_page():
    r=rec(); r['review_candidates']['cash_flow']=[{'pdf_page':7,'basis_hint':'consolidated_candidate'}]
    with pytest.raises(ValueError): select_pages(r)


def test_bad_slot():
    with pytest.raises(ValueError): expected_source('../bad')


def test_export_and_hash_failure(tmp_path):
    r=rec(); path=tmp_path/r['source_path']; path.parent.mkdir(parents=True)
    d=pdfium.PdfDocument.new()
    for _ in range(6): d.new_page(100,100).close()
    d.save(path); d.close(); r['source_sha256']=sha256(path)
    r['review_candidates']['cash_flow']=[{'pdf_page':5,'basis_hint':'consolidated_candidate'}]
    result=export_report(r,tmp_path,tmp_path/'subset.pdf')
    assert [x['original_pdf_page'] for x in result['page_map']]==[4,5,6]
    assert result['render_checks_passed']==3
    r['source_sha256']='bad'
    with pytest.raises(ValueError,match='checksum'): export_report(r,tmp_path,tmp_path/'bad.pdf')
