"""Reconcile the 180 reviewed quarterly targets, without approving financial facts."""
import argparse
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path
from build_candidate_register import ROOT, file_hash, load, require, fiscal, source_path, obj_hash

BASE='data/processed/extraction'
INPUTS={
 'core_source_review_tcs_reliance_v2/comparison_results.json':'comparison_results(1).json',
 'core_source_review_hul_v1/comparison_results.json':'comparison_results(2).json',
 'core_source_review_hdfc_v1/comparison_results.json':'comparison_results(3).json',
 'core_source_review_maruti_v1/comparison_results.json':'comparison_results(4).json',
 'core_gap_recovery_v1/recovered_candidates.json':'recovered_candidates.json',
 'unified_candidates_v1/conflict_review.json':'conflict_review(1).json',
}
# Frozen digest of Mac outputs reviewed before designing this reconciliation.
DIGESTS = {'core_source_review_tcs_reliance_v2/comparison_results.json': '3316f66e728874f5124e34c3f6ea628ab8cb717d9036873b595fa96bb151def0', 'core_source_review_hul_v1/comparison_results.json': '46bdf38837a4e378ae366626dc94bdd44cbe18b30a0db99a45ffdddc09c381c8', 'core_source_review_hdfc_v1/comparison_results.json': 'fb0f8a47ea912d2d1dd1ccb94848d1630207add1e167c199094ee013a0a51315', 'core_source_review_maruti_v1/comparison_results.json': 'dc97e850782f453a7332b69fd6feee1f35e08b26c118f1b22cc8c2e809f61bab', 'core_gap_recovery_v1/recovered_candidates.json': '860db2169424cc1733fe5797c574ab72453e0e7c44f3d922ae3ab6c65b7896cb', 'unified_candidates_v1/conflict_review.json': '2561384a7a3275982008f7d4e69234da1b73c9276e8d5c3400e0b3ae5258d21a'}
METRICS={'TCS':('revenue_from_operations','total_income','profit_for_period'), 'RELIANCE':('revenue_from_operations','total_income','profit_for_period'), 'MARUTI':('revenue_from_operations','total_income','profit_for_period'), 'HINDUNILVR':('sale_of_products','total_income','profit_for_period'), 'HDFCBANK':('interest_earned','total_income','net_profit_attributable_to_group')}
LITERAL='profit_after_tax_including_associate_jv_share'
MATCH={'exact_numeric_unit_match','numeric_match_unit_visually_corroborated'}

def num(x):
    v=Decimal(str(x)); require(v.is_finite(),'Nonfinite value'); return v

def key(r):return r['ticker'],r['slot_id'],r.get('requested_metric',r['metric'])

def expected_keys():
    return {(t,f'{t}-{fy}-Q{q}-QR',m) for t,ms in METRICS.items() for fy in ('2023-24','2024-25','2025-26') for q in range(1,5) for m in ms}

def validate_meta(r):
    t,s,m=key(r); fy,q=fiscal(r['period_end'],r['duration_months'],'duration')
    require((t,s,m) in expected_keys() and s==f'{t}-{fy}-{q}-QR' and r['duration_months']==3 and r['basis']=='consolidated' and r['unit']=='INR crore','Unexpected target metadata')
    require(r['source_path']==str(source_path(t,s)),'Source path mismatch')
    require(r['approved_for_ingestion'] is False and r['independent_human_review'] is False,'Unexpected approval status')

def bridge_values(r):
    e=r['recovery_evidence']; raw=e['raw_lines']; i=next(i for i,l in enumerate(raw) if l.lower().startswith('profit after tax and share of profit'))
    line=raw[i+1].strip(); toks=line.split(); require(len(toks) in (4,5,6),'Unexpected comparative columns')
    require(all(re.fullmatch(r'-?\d+(?:,\d{3})*',v) for v in toks),'Malformed comparative number')
    vals=[num(v.replace(',','')) for v in toks]; require(vals[0]==num(r['value']),'Current value not aligned');return vals

def reconcile(refs,recovered,conflicts):
    rmap={key(r):r for r in refs}; gmap={key(r):r for r in recovered}
    require(len(refs)==len(rmap)==180 and set(rmap)==expected_keys(),'Missing or duplicate review targets')
    gaps={k for k,r in rmap.items() if r['status'] not in MATCH}
    require(len(recovered)==len(gmap)==10 and set(gmap)==gaps,'Missing or duplicate recovered targets')
    bridges=[]; records=[]
    for k,r in sorted(rmap.items()):
        validate_meta(r); v=num(r['source_value']); g=gmap.get(k)
        flags=set(r.get('review_flags',[]))|{'independent_financial_validation_pending','source_identity_review_pending','operations_scope_review'}
        if g:
            validate_meta(g)
            require(g['recovery_id']==obj_hash({a:b for a,b in g.items() if a!='recovery_id'}),'Recovery ID mismatch')
            require(all(g[f]==r[f] for f in ('source_path','source_sha256','period_end','duration_months','basis','unit','pdf_page','column_number')) and g['source_reading_match'] is True and num(g['value'])==v,'Gap source mismatch')
            flags.update(g['review_flags'])
            if k[0]=='RELIANCE':
                require(r['status']=='metric_definition_review' and g['metric']==LITERAL and g['status']=='literal_metric_recovered_equivalence_pending','Unexpected literal metric')
                e=g['recovery_evidence'];require(num(e['profit_after_tax'])+num(e['associate_jv_share'])==v==num(e['owners_profit'])+num(e['non_controlling_interest']),'Profit bridge arithmetic failure')
                fy,q=fiscal(r['period_end'],3,'duration'); y=int(fy[:4]); prev=f'{y-1}-{y%100:02d}'; old=rmap[(k[0],f'RELIANCE-{prev}-{q}-QR','profit_for_period')]
                require(bridge_values(g)[2]==num(old['source_value']),'Prior-year profit bridge mismatch')
                bridges.append({'current_slot':k[1],'prior_year_slot':old['slot_id'],'current_value':str(v),'prior_year_reported_value':old['source_value'],'prior_year_comparative_value':str(bridge_values(g)[2]),'prior_source_sha256':old['source_sha256'],'current_source_sha256':g['source_sha256'],'comparative_column_number':3,'checks_passed':2,'decision':'provisional_filing_specific_alias'})
                flags.add('filing_specific_alias_pending_financial_approval'); flags.discard('metric_equivalence_pending')
            else:
                require(k[0]=='TCS' and r['status']=='source_reading_only_missing_candidate' and g['metric']==k[2] and g['status']=='exact_target_recovered_pending_approval','Unexpected recovered metric')
        else:
            require(r['status'] in MATCH and num(r['candidate_value'])==v and r['candidate_unit']=='INR crore','Candidate comparison mismatch')
        if k[0]=='HDFCBANK':flags.add('merger_comparability_review')
        if k[0]=='MARUTI':flags.add('comparative_versions_review')
        scope=r.get('operations_scope','as_reported_unspecified')
        if k[0]=='RELIANCE' and k[2]=='profit_for_period' and not g:scope='total_as_reported'
        rec={'ticker':k[0],'slot_id':k[1],'metric':k[2],'literal_metric':g['metric'] if g else r['metric'],'source_label':r['source_label'],'value':str(v),'unit':'INR crore','basis':'consolidated','period_end':r['period_end'],'duration_months':3,'operations_scope':scope,'reporting_version':'original_quarter_filing','source_path':r['source_path'],'source_sha256':r['source_sha256'],'locator':r.get('locator') or {'format':'pdf','pdf_page':r['pdf_page'],'column_number':r['column_number']},'review_id':r['review_id'],'recovery_id':g['recovery_id'] if g else None,'metric_mapping_status':'provisional_filing_specific_alias' if g and k[0]=='RELIANCE' else 'exact_target_source_match','review_flags':sorted(flags),'cross_period_calculation_allowed':False,'cross_company_comparison_allowed':False,'approved_for_ingestion':False,'independent_human_review':False,'source_review':r,'recovery_record':g}
        rec['reconciled_id']=obj_hash(rec);records.append(rec)
    require(len(bridges)==8,'Missing profit bridges')
    require(len(conflicts)==34 and len({c['group_id'] for c in conflicts})==34,'Unexpected conflict register')
    counts=Counter(c['status'] for c in conflicts if c['scope_status']=='in_scope')
    require(sum(counts.values())==29,'Unexpected in-scope conflict count')
    require(all(c['approved_for_ingestion'] is False for c in conflicts),'Conflict approved unexpectedly')
    return records,bridges,conflicts

def run(root):
    base=root/BASE; inputs={}
    for path in INPUTS:
        f=base/path; require(file_hash(f)==DIGESTS[path],'Frozen comparison input changed: '+path); inputs[path]=load(f)
    refs=sum([inputs[p] for p in list(INPUTS)[:4]],[]); rec,bridges,conflicts=reconcile(refs,inputs[list(INPUTS)[4]],inputs[list(INPUTS)[5]])
    hashes={}
    for r in rec:
        p=r['source_path'];
        if p not in hashes:hashes[p]=file_hash(root/p)
        require(hashes[p]==r['source_sha256'],'Source bytes changed: '+p)
    require(len(hashes)==60,'Expected 60 source files')
    summary={'version':'core-reconciliation-v1','targets':len(rec),'source_files_hash_checked':len(hashes),'exact_target_source_matches':sum(r['metric_mapping_status']=='exact_target_source_match' for r in rec),'provisional_filing_specific_aliases':len(bridges),'prior_year_comparative_bridges_matched':len(bridges),'reliance_current_quarter_arithmetic_checks':sum(b['checks_passed'] for b in bridges),'in_scope_conflict_groups_retained':sum(c['scope_status']=='in_scope' for c in conflicts),'out_of_scope_conflict_groups_retained':sum(c['scope_status']!='in_scope' for c in conflicts),'cross_period_calculation_allowed':0,'cross_company_comparison_allowed':0,'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    out=base/'core_reconciliation_v1';out.mkdir(parents=True,exist_ok=True)
    for name,val in [('reconciled_candidates',rec),('reliance_profit_bridges',bridges),('conflicts_retained',conflicts),('summary',summary)]:
        tmp=out/(name+'.tmp');tmp.write_text(json.dumps(val,indent=2,ensure_ascii=False)+'\n');tmp.replace(out/(name+'.json'))
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable source terms permit local processing')
    print(json.dumps(run(a.root.resolve()),indent=2));print('Output: data/processed/extraction/core_reconciliation_v1')
if __name__=='__main__':main()
