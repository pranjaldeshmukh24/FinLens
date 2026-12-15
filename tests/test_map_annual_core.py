import copy
from decimal import Decimal
import json
from pathlib import Path
import pytest
from src import map_annual_core as m

ROWS=json.loads((m.ROOT/m.REGISTER).read_text())['rows']

def test_frozen_register():
    assert m.sha256(m.ROOT/m.REGISTER)==m.REGISTER_HASH
    assert len(m.validate_register(ROWS))==15

def test_unit_conversion():
    assert m.amount('323385','INR million')==Decimal('32338.5')
    assert m.amount('-118648','INR million')==Decimal('-11864.8')
    assert m.amount('4030194.26','INR crore')==Decimal('4030194.26')

def test_reject_invalid_amount():
    for val,unit in [('NaN','INR crore'),('1,000','INR crore'),('1','USD')]:
        with pytest.raises(ValueError): m.amount(val,unit)

def test_anchor_strict():
    row={'source_text_line':'Revenue from operations 12 2,55,32ϰ 2,ϰ0,893'}
    assert m.row_anchor_present(row,'Other row\nRevenue from operations 12 2,55,32ϰ 2,ϰ0,893\n')
    assert not m.row_anchor_present(row,'Revenue from operations 12 2,55,324 2,40,893')

def test_reject_duplicate():
    rows=copy.deepcopy(ROWS); rows[1]=rows[0]
    with pytest.raises(ValueError): m.validate_register(rows)

def test_reject_wrong_period():
    rows=copy.deepcopy(ROWS); rows[0]['duration_months']=12
    with pytest.raises(ValueError): m.validate_register(rows)

def test_source_mismatch(tmp_path):
    path=tmp_path/m.expected_path(ROWS[0]['slot_id']); path.parent.mkdir(parents=True); path.write_bytes(b'changed')
    with pytest.raises(ValueError,match='checksum mismatch'): m.verify_report(tmp_path,[ROWS[0]])

def test_versions_and_permissions():
    a=[m.observation(r) for r in ROWS]; b=[m.observation(r,True) for r in ROWS]; pairs=m.compare_versions(a,b)
    assert len(a)==len(b)==105 and len(pairs)==70
    assert len({r['observation_id'] for r in a+b})==210
    assert sum(r['numeric_status']=='different' for r in pairs)==6
    assert all(not r['approved_for_ingestion'] and not r['calculation_allowed'] for r in a+b+pairs)
    assert sum(r['in_scope'] for r in b)==70

def test_prior_period_metadata():
    r=ROWS[0]; a=m.observation(r,True)
    assert a["financial_year"]=="2022-23" and a["source_financial_year"]=="2023-24"
    assert not a["in_scope"]
