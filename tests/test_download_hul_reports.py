import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from download_hul_reports import resolve, heading_for, official, QUARTERS
import pytest

HTML='''<main><article><h3>June Quarterly Results 2023</h3><a href="/files/june23.pdf">Results (PDF 1 MB)</a><a href="/files/june23.xlsx">Results in Excel (XLSX 1 MB)</a><a href="/files/pres.pdf">Presentation (PDF 2 MB)</a></article><article><h3>September Quarterly Results 2023</h3><a href="/files/sep23.pdf">Results (PDF 1 MB)</a></article></main>'''

def test_exact_quarter_pdf():
    assert resolve(HTML,QUARTERS,'June Quarterly Results 2023','pdf')=='https://www.hul.co.in/files/june23.pdf'
    assert resolve(HTML,QUARTERS,'September Quarterly Results 2023','pdf').endswith('/sep23.pdf')

def test_excel_and_missing():
    assert resolve(HTML,QUARTERS,'June Quarterly Results 2023','xlsx').endswith('/june23.xlsx')
    assert resolve(HTML,QUARTERS,'September Quarterly Results 2023','xlsx') is None

def test_fiscal_year_mapping():
    assert heading_for({'FY':'2025-26','Period':'Q4'})=='March Quarterly Results 2026'
    assert heading_for({'FY':'2025-26','Period':'Q1'})=='June Quarterly Results 2025'

def test_ambiguity_and_host():
    with pytest.raises(ValueError):
        resolve(HTML.replace('Presentation (PDF 2 MB)','Results (PDF 2 MB)'),QUARTERS,'June Quarterly Results 2023','pdf')
    assert not official('https://www.hul.co.in.evil.test/files/a.pdf','.pdf')
    assert not official('https://www.hul.co.in/files/a.pdf?x=1','.pdf')

def test_annual_heading_and_link():
    html='<article><h3>Annual Report 2023 - 24</h3><a href="/files/annual23.pdf">Annual Report 2023 - 24 (PDF 20 MB)</a></article>'
    assert resolve(html,QUARTERS,'Annual Report 2023-24','pdf').endswith('annual23.pdf')
