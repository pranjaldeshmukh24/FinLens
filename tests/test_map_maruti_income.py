import sys
from pathlib import Path
from decimal import Decimal
from unittest.mock import patch
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import map_maruti_income as m

def test_number_valid():
    assert m.number('323,385')==Decimal(323385)
    assert m.number('(1,234)')==Decimal(-1234)

def test_number_rejects_bad_tokens():
    for t in ['323,385]','333.169','3,23,385','14 644','48,SS0','-','(12','1,23']:
        with pytest.raises(ValueError):m.number(t)

def test_unit_conversion():
    assert m.to_crore(Decimal(323385),'INR million')==Decimal('32338.5')
    with pytest.raises(ValueError):m.to_crore(Decimal(1),'INR crore')

def test_period():
    assert m.period('MARUTI-2025-26-Q4-QR')=='2026-03-31'
    assert m.period('MARUTI-2023-24-Q1-QR')=='2023-06-30'
    with pytest.raises(ValueError):m.period('MARUTI-2023-25-Q1-QR')

def test_arithmetic():
    v={k:Decimal(n) for k,n in zip(m.ROWS,[323385,9784,333169,301477,552,70,32314,7062,25252])}
    assert [x['status'] for x in m.checks(v)]==['exact']*3
    v['IX']+=1
    assert m.checks(v)[-1]['status']=='mismatch'

def test_native_strict():
    assert m.native_token('II Other income 9,784 7,429 810 21,407','II',4)[0]=='9,784'
    assert m.native_token('II Other income 9.784 7,429 810 21,407','II',4)[0] is None
    assert m.native_token('II Other income 9,784 7,429 810','II',4)[0] is None

def test_hash_gate(tmp_path):
    p=tmp_path/'a.pdf';p.write_bytes(b'changed')
    rows,review=m.map_doc(p,{'slot_id':'MARUTI-2023-24-Q1-QR','pdf_page':3,'source_sha256':'invalid'})
    assert not rows and review['reason']=='source hash mismatch'

def test_conflict_gate(tmp_path):
    from unittest.mock import MagicMock
    p=tmp_path/'a.pdf';p.write_bytes(b'source')
    ref=dict(slot_id='MARUTI-2023-24-Q1-QR',pdf_page=1,source_sha256=m.sha(p),period_end='2023-06-30',basis='consolidated',duration_months=3,source_unit='INR million',column_count=4,header='test',values={k:'1' for k in m.ROWS})
    pdf=MagicMock();pdf.pages=[MagicMock()];pdf.pages[0].extract_text.return_value='II Other income 2 3 4 5'
    with patch.object(m.pdfplumber,'open') as op:
        op.return_value.__enter__.return_value=pdf
        rows,review=m.map_doc(p,ref)
    assert len(rows)==8 and review['status']=='partial_pending_review' and len(review['conflicts'])==1
    assert 'other_income' not in {f['metric'] for f in rows}
