import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import pytest
from reconcile_core_metrics import expected_keys, bridge_values, validate_meta, reconcile, num
from decimal import Decimal

def sample():
    return {'ticker':'RELIANCE','slot_id':'RELIANCE-2024-25-Q1-QR','metric':'profit_after_tax_including_associate_jv_share','requested_metric':'profit_for_period','value':'100','period_end':'2024-06-30','duration_months':3,'basis':'consolidated','unit':'INR crore','source_path':'data/raw/RELIANCE/2024-25/quarterly_results/RELIANCE-2024-25-Q1-QR.pdf','approved_for_ingestion':False,'independent_human_review':False,'recovery_evidence':{'raw_lines':['Profit After Tax and Share of Profit / (Loss) of Associates','100 90 80 300','and Joint Ventures']}}

def test_expected_coverage():
    assert len(expected_keys())==180
    assert len({(t,s) for t,s,m in expected_keys()})==60

def test_bridge_column():
    assert bridge_values(sample())[2]==Decimal('80')

def test_bridge_malformed():
    r=sample();r['recovery_evidence']['raw_lines'][1]='100 90 8S 300'
    with pytest.raises(ValueError):bridge_values(r)

def test_current_alignment():
    r=sample();r['value']='1'
    with pytest.raises(ValueError):bridge_values(r)

def test_period_mismatch():
    r=sample();r['period_end']='2024-09-30'
    with pytest.raises(ValueError):validate_meta(r)

def test_approval_rejected():
    r=sample();r['approved_for_ingestion']=True
    with pytest.raises(ValueError):validate_meta(r)

def test_nonfinite():
    with pytest.raises(ValueError):num('NaN')

def test_missing_targets():
    with pytest.raises(ValueError):reconcile([],[],[])
