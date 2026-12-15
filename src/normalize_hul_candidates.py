"""Local HUL candidate normalization and conservative reconciliation queue.
No automatic fact approval, no network, no replacement of source versions.
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from extract_hul_structured import ROOT, digest, norm, coord, numeric

VERSION='hul-normalized-v1'
INPUTS={'hul_structured_v1':'hul-income-v1','hul_other_v2':'hul-other-v2'}
SCOPE={'2023-24','2024-25','2025-26'}
# Deliberately narrow aliases; all other labels remain section-qualified.
TOTALS={
 ('balance_sheet',('assets',),'total - assets'):'total_assets',
 ('balance_sheet',('equity and liabilities',),'total - equity and liabilities'):'total_equity_and_liabilities',
 ('balance_sheet',('assets','current assets'),'total - current assets'):'total_current_assets',
 ('balance_sheet',('assets','non-current assets'),'total - non-current assets'):'total_noncurrent_assets',
 ('balance_sheet',('equity and liabilities','equity'),'total - equity'):'total_equity',
 ('balance_sheet',('equity and liabilities','current liabilities'),'total - current liabilities'):'total_current_liabilities',
 ('balance_sheet',('equity and liabilities','non-current liabilities'),'total - non-current liabilities'):'total_noncurrent_liabilities',
 ('cash_flow',('cash flows from operating activities',),'net cash flows generated from operating activities - [a]'):'net_cash_flow_operating',
 ('cash_flow',('cash flows from financing activities',),'net cash flows used in financing activities - [c]'):'net_cash_flow_financing',
}

def sha(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()

def normalize(f, origin):
    if f.get('candidate_id')!=sha({k:v for k,v in f.items() if k!='candidate_id'}):raise ValueError('Candidate ID mismatch')
    if f['ticker']!='HINDUNILVR' or f['status']!='candidate_pending_review' or f['approved_for_ingestion'] is not False or f['unit']!='INR crore':raise ValueError('Unexpected input status, ticker or unit')
    if f['basis'] not in ('standalone','consolidated'):raise ValueError('Unexpected basis')
    typ=f.get('statement_type','income_statement'); kind=f.get('period_kind','duration'); months=f['duration_months']; end=date.fromisoformat(f['period_end'])
    if typ not in ('income_statement','segment','balance_sheet','cash_flow'):raise ValueError('Unexpected statement type')
    if end.month not in (3,6,9,12) or end.day!={3:31,6:30,9:30,12:31}[end.month]:raise ValueError('Unexpected fiscal period end')
    y=end.year-(end.month==3); fy=f'{y}-{(y+1)%100:02d}'
    if f['fy']!=fy or (kind=='point_in_time' and months!=0) or (kind=='duration' and months not in (3,6,9,12)) or kind not in ('point_in_time','duration'):raise ValueError('Period metadata mismatch')
    if months in (6,9,12) and end.month!={6:9,9:12,12:3}[months]:raise ValueError('Duration and end mismatch')
    period={6:'H1',9:'9M',12:'FY'}.get(months,{3:'Q4',6:'Q1',9:'Q2',12:'Q3'}[end.month])
    if f['period']!=period:raise ValueError('Period label mismatch')
    v=Decimal(f['value'])
    if not v.is_finite():raise ValueError('Nonfinite value')
    value=format(v.normalize(),'f') if v else '0'
    section=tuple(norm(x) for x in f.get('section_path',[])); label=norm(f['raw_label']);role=f.get('measurement_role','reported_value')
    if typ=='income_statement':metric=f['metric']; method='existing_income_metric'
    elif (typ,section,label) in TOTALS:metric=TOTALS[typ,section,label];method='explicit_total_alias'
    else:metric=None;method='section_qualified_label'
    if not label or (typ!='income_statement' and not section):raise ValueError('Missing label/section')
    evidence=f.get('unit_evidence',{}).get('method','explicit_workbook_header')
    if evidence not in ('explicit_workbook_header','explicit_companion_pdf_header','inferred_cross_statement_unit'):raise ValueError('Unexpected unit evidence')
    flags=[]
    if evidence=='inferred_cross_statement_unit':flags.append('inferred_unit_review')
    if role in ('opening_balance','closing_balance'):flags.append('cash_balance_effective_date_review')
    if typ=='segment':flags.append('segment_definition_review')
    if method=='section_qualified_label':flags.append('canonical_metric_mapping_pending')
    if f['operations_scope'] in ('as_reported_unspecified','as_reported_pending_review'):flags.append('operations_scope_review')
    # Never merge differing statements, basis, scopes, duration, roles, or segment hierarchies.
    key={'ticker':f['ticker'],'statement_type':typ,'basis':f['basis'],'metric_identity':metric if metric is not None else {'section':list(section),'label':label},'operations_scope':f['operations_scope'],'period_end':f['period_end'],'duration_months':months,'period_kind':kind,'measurement_role':role,'unit':'INR crore'}
    return {'observation_id':f['candidate_id'],'group_id':sha(key),'group_key':key,'source_version':origin,'source':f,'normalized_value':value,'canonical_metric':metric,'mapping_method':method,'scope_status':'in_scope' if fy in SCOPE else 'outside_scope','unit_evidence_method':evidence,'review_flags':flags,'status':'candidate_pending_review','approved_for_ingestion':False}

def check_source(f, root, cache):
    from openpyxl import load_workbook
    rel=Path(f['source_path']); expected=Path('data/raw/HINDUNILVR')/f['slot_id'].split('-',1)[1][:7]/'quarterly_results_excel'/(f['slot_id']+'.xlsx')
    if rel!=expected:raise ValueError('Unexpected workbook path')
    if rel not in cache:
        path=root/rel
        cache[rel]=(digest(path),load_workbook(path,data_only=False,keep_links=False))
    actual, wb=cache[rel]
    if actual!=f['source_sha256']:raise ValueError('Workbook checksum mismatch')
    ws=wb[f['sheet']]; cell=ws[f['value_cell']]; label=ws[f['label_cell']]
    if coord(cell.coordinate)[0]!=coord(label.coordinate)[0]:raise ValueError('Value/label row mismatch')
    original=numeric({'data_type':cell.data_type,'value':cell.value})
    if original is None or Decimal(original)!=Decimal(f['value']) or str(label.value)!=f['raw_label']:raise ValueError('Workbook cell value or label mismatch')
    for c in f['header_cells']:
        if ws[c].value is None:raise ValueError('Missing header anchor')
    if f.get('unit_evidence'):
        e=f['unit_evidence']; companion=rel.parent.parent/'quarterly_results'/(f['slot_id']+'.pdf')
        if Path(e['pdf_path'])!=companion or e['xlsx_sha256']!=actual:raise ValueError('Companion path/hash mismatch')
        if companion not in cache:cache[companion]=(digest(root/companion),None)
        if cache[companion][0]!=e['pdf_sha256']:raise ValueError('Companion checksum mismatch')

def reconcile(observations):
    groups=defaultdict(list)
    for o in observations:groups[o['group_id']].append(o)
    result=[]
    for gid,items in sorted(groups.items()):
        vals=sorted({x['normalized_value'] for x in items},key=Decimal)
        status='conflicting_values' if len(vals)>1 else 'repeated_agreement' if len(items)>1 else 'single_observation'
        result.append({'group_id':gid,'key':items[0]['group_key'],'scope_status':items[0]['scope_status'],'status':status,'values':vals,'observations':[{'id':x['observation_id'],'slot_id':x['source']['slot_id'],'sheet':x['source']['sheet'],'value_cell':x['source']['value_cell'],'value':x['normalized_value'],'unit_evidence':x['unit_evidence_method']} for x in items],'distinct_filings':len({x['source']['slot_id'] for x in items}),'review_flags':sorted({y for x in items for y in x['review_flags']}),'approved_for_ingestion':False})
    return result

def run(root):
    base=root/'data/processed/extraction'; observations=[]; seen=set(); cache={}; input_hashes={}
    try:
        for folder,version in INPUTS.items():
            source=base/folder/'candidate_facts.json'; summary=json.loads((base/folder/'summary.json').read_text()); fs=json.loads(source.read_text())
            if summary['version']!=version or summary['candidate_facts']!=len(fs) or summary['workbooks']!=12 or summary['workbook_errors']!=0:raise ValueError('Input summary mismatch or incomplete extraction')
            input_hashes[folder]=digest(source)
            for f in fs:
                o=normalize(f,version)
                if o['observation_id'] in seen:raise ValueError('Duplicate candidate ID')
                check_source(f,root,cache);seen.add(o['observation_id']);observations.append(o)
    finally:
        for _,wb in cache.values():
            if wb is not None:wb.close()
    groups=reconcile(observations); conflicts=[g for g in groups if g['status']=='conflicting_values']
    summary={'version':VERSION,'input_hashes':input_hashes,'observations':len(observations),'source_cell_matches':len(observations),'by_type':dict(Counter(o['group_key']['statement_type'] for o in observations)),'by_basis':dict(Counter(o['group_key']['basis'] for o in observations)),'scope_observations':dict(Counter(o['scope_status'] for o in observations)),'mapping_methods':dict(Counter(o['mapping_method'] for o in observations)),'unit_evidence':dict(Counter(o['unit_evidence_method'] for o in observations)),'groups':len(groups),'group_status':dict(Counter(g['status'] for g in groups)),'in_scope_group_status':dict(Counter(g['status'] for g in groups if g['scope_status']=='in_scope')),'review_flags':dict(Counter(y for o in observations for y in o['review_flags'])),'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    out=base/'hul_normalized_v1';out.mkdir(parents=True,exist_ok=True)
    for name,obj in [('normalized_candidates',observations),('reconciliation_groups',groups),('conflict_review',conflicts),('summary',summary)]:
        tmp=out/(name+'.tmp');tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n');tmp.replace(out/(name+'.json'))
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable source terms permit local processing')
    print(json.dumps(run(a.root.resolve()),indent=2));print('Output: data/processed/extraction/hul_normalized_v1')
if __name__=='__main__':main()
