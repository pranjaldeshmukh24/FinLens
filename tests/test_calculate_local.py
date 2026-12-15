import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import pytest
from calculate_local import calculate, previous_period
from answer_local import REF_KEYS
from chunk_verified_facts import fact_line
P='quarter ended 2026-03-31'; Q='quarter ended 2025-12-31'; Y='quarter ended 2025-03-31'; M='Revenue from operations'
def fact(i,p,v,**kw):
    return dict(fact_id=i,ticker='TCS',slot_id='synthetic',pdf_page=1,sha256='test',source_url='synthetic',source_locator={},benchmark_case_id='row1',metric=M,period=p,value=v,currency='INR',unit='crore',reporting_basis='consolidated')|kw
F=[fact('a',P,'70698'),fact('b',Q,'67087'),fact('c',Y,'64479'),fact('d',P,'13784',metric='Profit for the period',benchmark_case_id='row2')]
def hits(fs): return [dict(text=fact_line(f),complete_fact_ids=[f['fact_id']],partial_fact_ids=[],source_refs=[{k:f[k] for k in REF_KEYS}]) for f in fs]
def run(op='yoy',fs=F,**kw): return calculate(hits(fs),fs,'TCS',M,P,op,**kw)
def test_yoy(): assert run()['result']=='9.65'
def test_qoq(): assert run('qoq')['result']=='5.38'
def test_difference(): assert run('difference',previous=Y)['result']=='6219.00'
def test_ratio(): assert calculate(hits(F),F,'TCS','Profit for the period',P,'ratio',denominator_metric=M)['result']=='19.50'
def test_periods():
    assert previous_period('quarter ended 2025-06-30','qoq')=='quarter ended 2025-03-31'
    assert previous_period('year ended 2026-03-31','yoy')=='year ended 2025-03-31'
    with pytest.raises(ValueError): previous_period('year ended 2026-03-31','qoq')
def test_missing(): assert run(fs=F[:2])['reason']=='missing_complete_operand'
def test_zero(): assert run(fs=[F[0],{**F[2],'value':'0'}])['reason']=='nonpositive_denominator'
def test_negative(): assert run(fs=[F[0],{**F[2],'value':'-1'}])['reason']=='nonpositive_denominator'
def test_units(): assert run(fs=[F[0],{**F[2],'unit':'million'}])['reason']=='incompatible_or_unsupported_units'
def test_conflict(): assert run(fs=F+[fact('e',Y,'1')])['reason']=='conflicting_evidence'
def test_other_source(): assert run(fs=[F[0],{**F[2],'slot_id':'other'}])['reason']=='different_source_or_row_requires_comparability_review'
def test_partial():
    h=hits(F); h[2]['complete_fact_ids']=[]; h[2]['partial_fact_ids']=['c']
    assert calculate(h,F,'TCS',M,P,'yoy')['reason']=='missing_complete_operand'
def test_tamper():
    h=hits(F); h[2]['text']='wrong'
    with pytest.raises(ValueError): calculate(h,F,'TCS',M,P,'yoy')
def test_wrong_period():
    with pytest.raises(ValueError): run('difference',previous='year ended 2025-03-31')
def test_basis(): assert run(fs=[F[0],{**F[2],'reporting_basis':'standalone'}])['reason']=='missing_complete_operand'
