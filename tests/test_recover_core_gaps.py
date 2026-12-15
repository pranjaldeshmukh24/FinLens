import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import pytest
from decimal import Decimal
from recover_core_gaps import recover_tcs, recover_reliance, wrapped, recover, recover_one

LINES=['Profit After Tax 100 200','Share of Profit / (Loss) of Associates and Joint','(3) 2','Ventures','Profit After Tax and Share of Profit / (Loss) of','97 202','Associates and Joint Ventures','Other comprehensive income','Net Profit attributable to:','a) Owners of the Company 90 190','b) Non-Controlling Interest 7 12']

def test_tcs_current_valid_comparative_corrupt():
    assert recover_tcs(['TOTAL INCOME 65,216 2S,000'],2,'total_income')[0]==Decimal('65216')

def test_tcs_invalid_current():
    with pytest.raises(ValueError):recover_tcs(['TOTAL INCOME 6S,216 20,000'],2,'total_income')

def test_tcs_wrong_column_count():
    with pytest.raises(ValueError):recover_tcs(['PROFIT FOR THE PERIOD 10 20 30'],2,'profit_for_period')

def test_tcs_duplicate():
    with pytest.raises(ValueError):recover_tcs(['TOTAL INCOME 10 20','TOTAL INCOME 30 40'],2,'total_income')

def test_wrapped_label():
    assert wrapped(['Share of Profit/ (Loss) of Associates','(3) 2','and Joint Ventures'],'share of profit / (loss) of associates and joint ventures',2)==Decimal('-3')

def test_reliance_arithmetic():
    value,evidence=recover_reliance(LINES,2);assert value==97 and evidence['checks_passed']==2

def test_reliance_conflict():
    bad=LINES.copy();bad[-1]='b) Non-Controlling Interest 8 12'
    with pytest.raises(ValueError):recover_reliance(bad,2)

def test_incomplete_gap_set():
    with pytest.raises(ValueError):recover(Path('.'),[],[])
