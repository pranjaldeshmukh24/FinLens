"""Compare frozen HUL source-cell readings against the local candidate register.
No automatic approval, no network requests; original reporting scopes retained.
"""
import argparse
import json
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path
from openpyxl import load_workbook
from build_candidate_register import ROOT, file_hash, load, require, fiscal, source_path, decimal_text, expected_slots
from prepare_financial_validation import check_register, build_queue

VERSION='core-source-review-hul-v1'
METRICS=('sale_of_products','total_income','profit_for_period')
# Observed header locations; not inferred from financial values.
# title, unit, quarter descriptor, month/day, year, Particulars column
HEADERS={
 '2023-24-Q1':('C10','I11','C13','C14','C15','E'),
 '2023-24-Q2':('D9','L10','D12','D13','D14','G'),
 '2023-24-Q3':('D9','L10','D12','D13','D14','G'),
 '2023-24-Q4':('C8','J9','C11','C12','C13','F'),
 '2024-25-Q1':('B10','I11','C13','C14','C15','E'),
 '2024-25-Q2':('C10','L11','D13','D14','D15','G'),
 '2024-25-Q3':('C10','L11','D13','D14','D15','G'),
 '2024-25-Q4':('C10','K11','D13','D14','D15','G'),
 '2025-26-Q1':('B11','I12','C14','C15','C16','E'),
 '2025-26-Q2':('B11','K12','C14','C15','C16','F'),
 '2025-26-Q3':('C10','L11','D13','D14','D15','G'),
 '2025-26-Q4':('C10','K11','D13','D14','D15','G'),
}

def key(r):return r['ticker'],r['slot_id'],r['metric']
def norm(s):return ' '.join(str(s).split()).casefold()

def read_source(q, workbook, digest):
    require(q['ticker']=='HINDUNILVR' and q['metric'] in METRICS,'Unexpected target')
    require(q['source_sha256']==digest,'Source checksum mismatch')
    require(q['source_path']==str(source_path(q['ticker'],q['slot_id'])),'Source path mismatch')
    require(q['basis']=='consolidated' and q['duration_months']==3,'Incorrect basis or duration')
    fy,quarter=fiscal(q['period_end'],3,'duration')
    require(q['slot_id']==f'HINDUNILVR-{fy}-{quarter}-QR','Period mismatch')
    loc=q['locator'];require(loc['format']=='xlsx' and loc['sheet']=='SEBI Consolidated','Unexpected sheet')
    s=workbook[loc['sheet']]; title,unit,period,day,year,labelcol=HEADERS[f'{fy}-{quarter}']
    d=date.fromisoformat(q['period_end']); daytext={3:'31st March',6:'30th June',9:'30th September',12:'31st December'}[d.month]
    require('consolidated financial results for the quarter' in norm(s[title].value),'Consolidated statement title missing')
    require(norm(daytext) in norm(s[title].value) and str(d.year) in str(s[title].value),'Statement title date mismatch')
    require(norm(s[unit].value)=='(rs in crores)','Currency unit mismatch')
    require(norm(s[period].value)=='the quarter ended','Quarter header mismatch')
    require(norm(s[day].value)==norm(daytext) and s[year].value==d.year,'Quarter date mismatch')
    value=s[loc['value_cell']];label=s[loc['label_cell']]
    require(value.column==s[day].column and label.column_letter==labelcol and value.row==label.row,'Row/column alignment mismatch')
    require(value.data_type=='n' and isinstance(value.value,(int,float)) and not isinstance(value.value,bool),'Not a literal numeric source cell')
    text=norm(label.value); metric=q['metric']
    require((metric=='sale_of_products' and text=='sale of products') or (metric=='total_income' and text=='total income') or (metric=='profit_for_period' and text in ('profit for the period (a+b)','profit for the period (a)','profit for the period / year (a)','profit for the period / year (c = a+b)')),'Metric label mismatch')
    # Use explicit preceding section headings only; unspecified is not a claim of total operations.
    continuing=any(norm(s.cell(i,label.column).value)=='continuing operations' for i in range(1,label.row))
    scope='total_as_reported' if metric=='profit_for_period' else 'continuing_operations' if continuing else 'as_reported_unspecified'
    require(scope==q['operations_scope_hint'],'Reporting scope mismatch')
    return {**{k:q[k] for k in ('ticker','slot_id','metric','review_id','observation_id','source_path','source_sha256','locator','period_end','duration_months','basis','group_status')},
        'source_value':decimal_text(value.value),'unit':'INR crore','source_label':str(label.value),'operations_scope':scope,
        'header_evidence':{c:str(s[c].value) for c in (title,unit,period,day,year)},
        'review_method':'direct_source_workbook_cell_and_header_review','independent_human_review':False}

def compare(queue, expected, refs):
    q={key(r):r for r in queue if r['ticker']=='HINDUNILVR'}; e={r['review_id']:r for r in expected}
    require(len(e)==len(expected),'Duplicate comparison ID')
    require(len({key(r) for r in refs})==len(refs) and {key(r) for r in refs}==set(q),'HUL review coverage mismatch')
    results=[]
    for r in refs:
        a=q[key(r)]; b=e[a['review_id']]
        for field in ('review_id','observation_id','source_path','source_sha256','locator','period_end','duration_months','basis','group_status'):
            require(r[field]==a[field],'Reference mismatch: '+field)
        require(r['review_id']==b['review_id'] and r['observation_id']==b['observation_id'] and r['source_sha256']==b['source_sha256'],'Candidate identity mismatch')
        require(r['operations_scope']==a['operations_scope_hint'],'Scope mismatch')
        rv=Decimal(r['source_value']); cv=Decimal(b['candidate_value']); require(rv.is_finite() and cv.is_finite(),'Nonfinite value')
        require(b['normalized_value'] is not None and Decimal(b['normalized_value'])==cv,'Normalized candidate mismatch')
        status='numeric_mismatch' if rv!=cv else 'unit_mismatch' if b['unit_candidate']!=r['unit'] else 'exact_numeric_unit_match'
        results.append(dict(r,status=status,candidate_value=b['candidate_value'],candidate_unit=b['unit_candidate'],approved_for_ingestion=False,review_flags=a['review_flags']))
    return results

def run(root,reference_file):
    base=root/'data/processed/extraction'; obs,groups,_=check_register(root,base/'unified_candidates_v1'); q,e,g=build_queue(obs,groups)
    old=base/'core_validation_v1'; require(q==load(old/'review_queue.json') and e==load(old/'private_candidate_comparison.json') and g==load(old/'coverage_gaps.json'),'Saved review queue differs from recomputed register')
    ref=load(reference_file);require(ref['version']==VERSION,'Unexpected reference version')
    require(ref['queue_sha256']==file_hash(old/'review_queue.json') and ref['gaps_sha256']==file_hash(old/'coverage_gaps.json'),'Reference bound to different queue')
    hq=[r for r in q if r['ticker']=='HINDUNILVR'];require(len(hq)==36 and {r['slot_id'] for r in hq}==expected_slots('HINDUNILVR'),'Unexpected HUL target coverage')
    actual=[]; books={}; hashes={}
    try:
        for r in hq:
            p=root/source_path(r['ticker'],r['slot_id'])
            if p not in books:
                hashes[p]=file_hash(p); books[p]=load_workbook(p,data_only=False)
            actual.append(read_source(r,books[p],hashes[p]))
    finally:
        for w in books.values():w.close()
    require(actual==ref['readings'],'Frozen source readings do not match current source cells and headers')
    results=compare(q,e,actual); counts=Counter(r['status'] for r in results)
    summary={'version':VERSION,'source_readings':len(results),'source_documents':len(hashes),'queued_compared':len(results),'exact_numeric_and_unit_candidate_matches':counts['exact_numeric_unit_match'],'comparison_match_rate':counts['exact_numeric_unit_match']/len(results),'statuses':dict(counts),'reporting_scopes':dict(Counter(r['operations_scope'] for r in results)),'precision_artifact_groups_in_queue':sum(r['group_status']=='precision_artifact_candidate' for r in results),'reference_sha256':file_hash(reference_file),'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    out=base/'core_source_review_hul_v1';out.mkdir(parents=True,exist_ok=True)
    for name,obj in [('comparison_results',results),('summary',summary)]:
        tmp=out/(name+'.tmp');tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n');tmp.replace(out/(name+'.json'))
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable source terms permit local processing')
    root=a.root.resolve();print(json.dumps(run(root,root/'data/processed/extraction/core_validation_v1/hul_source_reference_v1.json'),indent=2));print('Output: data/processed/extraction/core_source_review_hul_v1')
if __name__=='__main__':main()
