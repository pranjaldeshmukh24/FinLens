import csv
from pathlib import Path
from src.download_hdfc_reports import permitted_url
ROOT=Path(__file__).resolve().parents[1]
def test_hdfc_candidates():
    with (ROOT/'data/hdfc_acquisition_candidates_v1.csv').open() as f: rows=list(csv.DictReader(f))
    assert len(rows)==len({r['slot_id'] for r in rows})==13
    assert sum(bool(r['source_candidate_url']) for r in rows)==10
    assert all(permitted_url(r['source_candidate_url']) for r in rows if r['source_candidate_url'])
    assert all(r['expected_local_path'].endswith(r['slot_id']+'.pdf') for r in rows)
def test_hdfc_reject_external_urls():
    assert not permitted_url('https://example.com/content/dam/hdfcbankpws/in/en/a.pdf')
    assert not permitted_url('https://www.hdfc.bank.in/login.pdf')
    assert not permitted_url('http://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/a.pdf')
def test_hdfc_missing_url():
    assert not permitted_url('')
