"""Local diagnostic reconciliation; no fact approval or executable calculations."""
import argparse
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = Path('data/processed/extraction')
INPUTS = {
    'annual': ('annual_core_v1/current_candidates.json','c5ae259e4105f28fa4b05a7cb4ee17a510a88c0ba1a396e97096696e10526fa0'),
    'comparative': ('annual_core_v1/comparative_candidates.json','6dd058886c993024c7c643eaafc586a8e5ab6b397afdea2da97e57342ae018e8'),
    'version': ('annual_core_v1/version_review.json','777a65d617aa0b15324ff48e9f26bbaf12641eeec9104e085812bb1c69ffcc2d'),
    'quarterly': ('core_reconciliation_v1/reconciled_candidates.json','151eb087ba83711fa4c816f9fbb28117db5c7add2ddf24d8047e077e69b8f324'),
    'maruti': ('bank_auto_versions_v1/comparative_versions.json','ea6a446d51cb1181aad23b5423b94e149238b1a7ae09caa60a6d8e00d4c0438f'),
}
OUTPUT = BASE/'annual_quarterly_reconciliation_v1'

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def require(ok,msg):
    if not ok: raise ValueError(msg)

def number(v):
    n=Decimal(str(v)); require(n.is_finite(),'Nonfinite value'); return n

def text(v): return format(v,'f')

def load_inputs(root):
    out={}
    for key,(path,h) in INPUTS.items():
        data=json.loads((root/BASE/path).read_text())
        require(digest(data)==h,'Reviewed input changed: '+path)
        out[key]=data
    return out

def quarter_dates(fy):
    y=int(fy[:4]); return [f'{y}-06-30',f'{y}-09-30',f'{y}-12-31',f'{y+1}-03-31']

def compare_row(a, q, revisions):
    ticker=a['ticker']; metric=a['metric']; fy=a['financial_year']
    qm='sale_of_products' if ticker=='HINDUNILVR' and metric=='revenue_from_operations' else metric
    require(a['basis']=='consolidated' and a['duration_months']==12 and a['period_kind']=='duration' and a['normalized_unit']=='INR crore' and a['period_end']==quarter_dates(fy)[-1], 'Annual metadata mismatch')
    selected=sorted([r for r in q if r['ticker']==ticker and r['metric']==qm and r['period_end'] in quarter_dates(fy)],key=lambda r:r['period_end'])
    require([r['period_end'] for r in selected]==quarter_dates(fy),'Missing or duplicate quarters')
    require(all(r['basis']=='consolidated' and r['duration_months']==3 and r['unit']=='INR crore' and r['approved_for_ingestion'] is False for r in selected),'Quarter metadata mismatch')
    av=number(a['normalized_value']); scopes=[r['operations_scope'] for r in selected]
    result=dict(ticker=ticker,financial_year=fy,metric=metric,quarter_metric=qm,annual_observation_id=a['observation_id'],annual_value_crore=text(av),annual_source_path=a['source_path'],annual_pdf_page=a['pdf_page'],annual_scope=a['operations_scope'],quarters=[{k:r[k] for k in ('reconciled_id','slot_id','period_end','value','unit','operations_scope','source_path','source_sha256','locator','metric_mapping_status')} for r in selected],quarter_scopes=scopes,original_sum_crore=None,original_delta_crore=None,version_adjusted_sum_crore=None,version_adjusted_delta_crore=None,comparative_replacements=[],review_flags=['independent_financial_validation_pending','operations_scope_review'],approved_for_ingestion=False,calculation_allowed=False)
    if qm!=metric:
        result['status']='metric_definition_mismatch'; return result
    total=sum(number(r['value']) for r in selected); delta=av-total
    result.update(original_sum_crore=text(total),original_delta_crore=text(delta))
    if ticker=='HDFCBANK': result['review_flags'].append('merger_and_investment_accounting_review')
    if any(r['metric_mapping_status']=='provisional_filing_specific_alias' for r in selected): result['review_flags'].append('provisional_profit_alias_review')
    if a['operations_scope']=='continuing_operations' and any(s!='continuing_operations' for s in scopes):
        result['status']='reporting_scope_mismatch'; return result
    if ticker=='MARUTI' and fy=='2023-24':
        replacements=[]; adjusted=total
        for r in selected[:2]:
            v=[x for x in revisions if x['original_record_id']==r['reconciled_id'] and x['metric']==metric]
            require(len(v)==1,'Missing or duplicate revision'); v=v[0]
            require(v['original_slot']==r['slot_id'] and v['period_end']==r['period_end'] and v['basis']==r['basis'] and v['duration_months']==3 and v['original_sha256']==r['source_sha256'] and number(v['original_crore'])==number(r['value']) and v['approved_for_ingestion'] is False and v['calculation_allowed'] is False,'Revision metadata mismatch')
            require(number(v['original_million'])/10==number(v['original_crore']) and number(v['comparative_million'])/10==number(v['comparative_crore']) and number(v['comparative_crore'])-number(v['original_crore'])==number(v['delta_crore']),'Revision unit or delta mismatch')
            adjusted+=number(v['delta_crore']); replacements.append(v)
        result.update(comparative_replacements=replacements,version_adjusted_sum_crore=text(adjusted),version_adjusted_delta_crore=text(av-adjusted),status='version_adjusted_agreement' if av==adjusted else 'unresolved_numeric_difference')
        result['review_flags'].append('comparative_version_approval_pending')
    else: result['status']='original_numeric_agreement' if delta==0 else 'unresolved_numeric_difference'
    return result

def reconcile(data):
    a=data['annual']; q=data['quarterly']; c=data['comparative']; v=data['version']; m=data['maruti']
    require(len(a)==105 and len(q)==180 and len(c)==105 and len(v)==70 and len(m)==6,'Unexpected input coverage')
    require(all(r['approved_for_ingestion'] is False for r in a+q+c+v+m),'Unexpected approval')
    require(len({r['observation_id'] for r in a+c})==210 and len({r['reconciled_id'] for r in q})==180,'Duplicate IDs')
    current={r['observation_id']:r for r in a}; prior={r['observation_id']:r for r in c}
    for row in v:
        x=current[row['original_observation_id']]; y=prior[row['comparative_observation_id']]
        require(all(x[k]==y[k]==row[k] for k in ('ticker','metric','period_end')),'Annual version key mismatch')
        require(number(x['normalized_value'])==number(row['original_crore']) and number(y['normalized_value'])==number(row['comparative_crore']) and number(y['normalized_value'])-number(x['normalized_value'])==number(row['delta_crore']),'Annual version value mismatch')
    rows=[compare_row(r,q,m) for r in a if r['statement_type']=='income_statement']
    require(len(rows)==45 and len({(r['ticker'],r['financial_year'],r['metric']) for r in rows})==45,'Unexpected target coverage')
    differences=[r for r in v if r['numeric_status']=='different']
    summary=dict(version='annual-quarterly-reconciliation-v1',annual_candidates=len(a),quarterly_candidates=len(q),income_targets=len(rows),statuses=dict(Counter(r['status'] for r in rows)),annual_version_conflicts=len(differences),comparative_replacements=sum(len(r['comparative_replacements']) for r in rows),verified_facts=0,execution_allowed=0,cloud_ingestion_allowed=False,network_calls=0)
    return summary,rows,differences

def run(root):
    data=load_inputs(root)
    # Recheck source files against previously reviewed input checksums, without re-extracting.
    checked={}
    for r in data['annual']+data['quarterly']+data['comparative']:
        p=root/r['source_path']; require(p.resolve().is_relative_to(root.resolve()),'Source outside root')
        if p not in checked:
            with p.open('rb') as f: checked[p]=hashlib.file_digest(f,'sha256').hexdigest()
        require(checked[p]==r['source_sha256'],'Source changed: '+str(p))
    require(len(checked)==75,'Unexpected source coverage')
    summary,rows,diffs=reconcile(data); summary['source_files_hash_checked']=len(checked)
    out=root/OUTPUT; out.mkdir(parents=True,exist_ok=True)
    for name,obj in [('summary',summary),('annual_quarterly_review',rows),('annual_version_conflicts',diffs)]:
        p=out/(name+'.json'); tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n'); tmp.replace(p)
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--local-use-confirmed',action='store_true'); a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable terms permit local processing')
    print(json.dumps(run(ROOT),indent=2)); print('Output:',OUTPUT)
