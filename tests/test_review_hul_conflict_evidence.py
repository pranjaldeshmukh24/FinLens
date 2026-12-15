import sys
from pathlib import Path
from decimal import Decimal
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from review_hul_conflict_evidence import classify, integer_format, display_integer, num
FMT='#,##0;(#,##0)'
def e(route,typ='income_statement',metric='profit_for_period'):
    return {'route':route,'original_group':{'key':{'unit':'INR crore','statement_type':typ,'metric_identity':metric}}}
def c(v,slot='HINDUNILVR-2024-25-Q3-QR',fmt=FMT):return {'value':v,'slot_id':slot,'number_format':fmt}
def test_precision():assert classify(e('precision_review'),[c('2989'),c('2989.000000000001')])==('display_equivalent_precision_candidate','2989')
def test_precision_reject_substantive():
    with pytest.raises(ValueError):classify(e('precision_review'),[c('2989'),c('2990')])
def test_precision_requires_format():
    with pytest.raises(ValueError):classify(e('precision_review'),[c('2989'),c('2989.000000000001',fmt='0.00')])
def test_segment_split():assert classify(e('segment_definition_notes_review','segment',{'label':'- foods'}),[c('3869'),c('3547','HINDUNILVR-2025-26-Q3-QR')])[0]=='demerger_scope_split_supported_pending_review'
def test_segment_same_version_rejected():
    with pytest.raises(ValueError):classify(e('segment_definition_notes_review','segment',{'label':'- foods'}),[c('3869'),c('3547')])
def test_expense_rounding_still_pending():assert classify(e('source_notes_and_measurement_review',metric='total_expenses'),[c('35865.15'),c('35865')])==('same_display_different_stored_value_pending_review',None)
def test_cash_difference():assert classify(e('source_notes_and_measurement_review','cash_flow'),[c('-11'),c('0')])==('unresolved_measurement_difference',None)
def test_outside_scope():assert classify(e('outside_scope_retained'),[c('1'),c('2')])==('outside_scope_retained',None)
