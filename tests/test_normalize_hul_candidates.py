import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from normalize_hul_candidates import normalize, reconcile, sha, check_source
import pytest
from openpyxl import Workbook
from extract_hul_structured import digest

def candidate(**changes):
    f={'ticker':'HINDUNILVR','slot_id':'HINDUNILVR-2025-26-Q1-QR','source_sha256':'test','source_path':'data/raw/HINDUNILVR/2025-26/quarterly_results_excel/HINDUNILVR-2025-26-Q1-QR.xlsx','sheet':'SEBI Consolidated','basis':'consolidated','metric':'total_income','raw_label':'Total income','label_cell':'B2','value_cell':'C2','value':'100.00','unit':'INR crore','operations_scope':'as_reported_unspecified','period_end':'2025-06-30','duration_months':3,'fy':'2025-26','period':'Q1','header_cells':['C1'],'status':'candidate_pending_review','approved_for_ingestion':False}
    f.update(changes);f['candidate_id']=sha(f);return f

def n(**changes):return normalize(candidate(**changes),'test')

def test_exact_decimal_and_pending():
    x=n();assert x['normalized_value']=='100' and not x['approved_for_ingestion']

def test_mutated_candidate_rejected():
    f=candidate();f['value']='999'
    with pytest.raises(ValueError,match='ID mismatch'):normalize(f,'test')

def test_fy_and_duration_distinct():
    q=n(period_end='2026-03-31',period='Q4');year=n(period_end='2026-03-31',period='FY',duration_months=12)
    assert q['group_id']!=year['group_id']
    with pytest.raises(ValueError):n(duration_months=12,period='FY')

def test_basis_scope_separate():
    assert len({n()['group_id'],n(basis='standalone')['group_id'],n(operations_scope='continuing_operations')['group_id']})==3

def test_hierarchy_separate():
    kw={'statement_type':'balance_sheet','raw_label':'- Investments','period_kind':'point_in_time','duration_months':0}
    a=n(**kw,section_path=['assets','current assets','financial assets']);b=n(**kw,section_path=['assets','non-current assets','financial assets'])
    assert a['group_id']!=b['group_id'] and a['canonical_metric'] is None

def test_repeated_values_and_conflicts():
    a=n();b=n(value='100',value_cell='D2');c=n(value='101',value_cell='E2')
    assert reconcile([a,b])[0]['status']=='repeated_agreement'
    g=reconcile([a,b,c])[0];assert g['status']=='conflicting_values' and g['values']==['100','101'] and len(g['observations'])==3 and not g['approved_for_ingestion']

def test_inferred_unit_and_outside_scope():
    a=n(period_end='2023-03-31',fy='2022-23',period='Q4',unit_evidence={'method':'inferred_cross_statement_unit'})
    assert a['scope_status']=='outside_scope' and 'inferred_unit_review' in a['review_flags']

def test_actual_cell_check(tmp_path):
    f=candidate();p=tmp_path/f['source_path'];p.parent.mkdir(parents=True);w=Workbook();s=w.active;s.title=f['sheet'];s['C1']='header';s['B2']='Total income';s['C2']=100;w.save(p);w.close();f['source_sha256']=digest(p);cache={}
    try:
        check_source(f,tmp_path,cache)
        with pytest.raises(ValueError,match='cell value'):check_source(dict(f,value='101'),tmp_path,cache)
        with pytest.raises(ValueError,match='checksum'):check_source(dict(f,source_sha256='wrong'),tmp_path,cache)
    finally:
        for _,w in cache.values():
            if w:w.close()
