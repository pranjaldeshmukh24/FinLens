import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import review_bank_auto_versions as m

@pytest.fixture
def inputs(tmp_path):
    dates=['2023-06-30','2023-09-30','2023-12-31','2024-03-31','2024-06-30','2024-09-30','2024-12-31','2025-03-31','2025-06-30','2025-09-30','2025-12-31','2026-03-31']
    records=[]
    for t,metrics in [('HDFCBANK',['interest_earned','total_income','net_profit_attributable_to_group']),('MARUTI',['revenue_from_operations','total_income','profit_for_period'])]:
        for i,date in enumerate(dates):
            slot=f'{t}-{i}'; path=slot+'.pdf'; (tmp_path/path).write_bytes(slot.encode()); h=m.sha(tmp_path/path)
            for metric in metrics:
                records.append(dict(ticker=t,slot_id=slot,metric=metric,source_path=path,source_sha256=h,period_end=date,value='100',unit='INR crore',basis='consolidated',duration_months=3,reconciled_id=slot+metric,approved_for_ingestion=False,cross_period_calculation_allowed=False,cross_company_comparison_allowed=False,independent_human_review=False))
    ix={(r['slot_id'],r['metric']):r for r in records}; compar=[]
    for i,j in [(0,4),(1,2)]:
        for metric in ('revenue_from_operations','total_income','profit_for_period'):
            a,b=ix[(f'MARUTI-{i}',metric)],ix[(f'MARUTI-{j}',metric)]
            compar.append(dict(original_slot=a['slot_id'],comparative_slot=b['slot_id'],metric=metric,original_million='1000',comparative_million='1010',original_sha256=a['source_sha256'],comparative_sha256=b['source_sha256']))
    ref=dict(register_digest=m.digest(records),notes=[],comparatives=compar)
    return records,ref,tmp_path

def test_counts(inputs):
    s,_,v,p=m.build(*inputs); assert (s['records'],s['source_files_hash_checked'],len(v),len(p))==(72,24,6,114)
def test_flags(inputs):
    s,*_=m.build(*inputs); assert s['evidence_flags']=={'hdfc_merger_boundary_confirmed':6,'investment_accounting_change_review':10,'smg_common_control_acquisition_version_boundary':9}
def test_no_permission(inputs):
    s,_,v,p=m.build(*inputs); assert s['execution_allowed']==0 and all(not x['execution_allowed'] for x in p) and all(not x['approved_for_ingestion'] for x in v)
def test_changed_register(inputs):
    r,ref,root=inputs;r[0]['value']='101'
    with pytest.raises(ValueError,match='Changed reconciled'):m.build(r,ref,root)
def test_changed_source(inputs):
    r,ref,root=inputs;(root/r[0]['source_path']).write_bytes(b'changed')
    with pytest.raises(ValueError,match='Source missing or changed'):m.build(r,ref,root)
def test_wrong_original(inputs):
    r,ref,root=inputs;ref['comparatives'][0]['original_million']='999'
    with pytest.raises(ValueError,match='Original source value mismatch'):m.build(r,ref,root)
def test_conversion(inputs):
    _,_,v,_=m.build(*inputs); assert v[0]['comparative_crore']=='101' and v[0]['delta_crore']=='1'
def test_approval_rejected(inputs):
    r,ref,root=inputs;r[0]['approved_for_ingestion']=True;ref['register_digest']=m.digest(r)
    with pytest.raises(ValueError,match='Unexpected approval'):m.build(r,ref,root)
