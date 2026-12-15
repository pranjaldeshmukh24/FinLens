import sys
from pathlib import Path
from decimal import Decimal
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from map_hdfc_income import number, crore, period, native_token, checks, map_doc

def test_lakh_conversion():
    assert crore(number('5116814','INR lakh'),'INR lakh')==Decimal('51168.14')

def test_negative_tax():
    assert number('(251.48)','INR crore')==Decimal('-251.48')

def test_ambiguous_punctuation():
    with pytest.raises(ValueError): number('26658,89','INR crore')
    with pytest.raises(ValueError): number('87066.940','INR crore')

def test_quarter_period():
    assert period('HDFCBANK-2025-26-Q4-QR')=='2026-03-31'
    with pytest.raises(ValueError): period('HDFCBANK-2025-27-Q4-QR')

def test_native_first_column():
    assert native_token('1 Interest earned (a)+(b)+(c)+(d) 23.00 24.00 25.00 26.00',1,4)[0]=='23.00'
    assert native_token('1 Interest earned 23.00 24.00',1,4)[0] is None

def test_provisions_label_variant():
    assert native_token('B Provisions (other than tax) and contingencies 1.00 2.00 3.00 4.00',8,4)[0]=='1.00'

def test_arithmetic_mismatch():
    assert checks({1:Decimal(5),2:Decimal(2),3:Decimal(8)})[0]['status']=='mismatch'

def test_changed_source_quarantined(tmp_path):
    f=tmp_path/'file.pdf';f.write_bytes(b'changed source')
    rows,review=map_doc(f,{'slot_id':'HDFCBANK-2023-24-Q1-QR','pdf_page':8,'source_sha256':'0'*64})
    assert rows==[] and review['reason']=='source hash mismatch'
