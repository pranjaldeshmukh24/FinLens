"""Compare a frozen HDFC visual reread with original and normalized local candidates.
No automatic approvals or network access. The frozen readings are not independent human gold.
"""
import argparse
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from build_candidate_register import ROOT, file_hash, load, require, fiscal, source_path, expected_slots
from prepare_financial_validation import check_register, build_queue
from map_hdfc_income import number

VERSION='core-source-review-hdfc-v1'
METRICS={'interest_earned':1,'total_income':3,'net_profit_attributable_to_group':16}

def key(r):return r['ticker'],r['slot_id'],r['metric']

def compare(queue, expected, refs, observations):
    q={key(r):r for r in queue if r['ticker']=='HDFCBANK'}
    e={r['review_id']:r for r in expected}; o={r['observation_id']:r for r in observations}
    require(len(e)==len(expected) and len(o)==len(observations),'Duplicate candidate identifiers')
    require(len(q)==36 and len(refs)==36 and len({key(r) for r in refs})==36 and {key(r) for r in refs}==set(q),'HDFC target coverage mismatch')
    require(set(q)=={('HDFCBANK',s,m) for s in expected_slots('HDFCBANK') for m in METRICS},'HDFC target set mismatch')
    results=[]
    for r in refs:
        a=q[key(r)]; b=e[a['review_id']]; obs=o[a['observation_id']]; f=obs['source']
        for field in ('review_id','observation_id','source_path','source_sha256','locator','period_end','duration_months','basis','group_status'):
            require(r[field]==a[field],'Reference mismatch: '+field)
        require(r['observation_id']==b['observation_id'] and r['source_sha256']==b['source_sha256']==obs['source_sha256'],'Candidate identity mismatch')
        fy,quarter=fiscal(r['period_end'],3,'duration')
        require(r['slot_id']==f'HDFCBANK-{fy}-{quarter}-QR' and r['basis']=='consolidated' and r['duration_months']==3,'Period/basis mismatch')
        require(r['source_path']==str(source_path('HDFCBANK',r['slot_id'])) and r['locator']['format']=='pdf' and r['locator']['column_number']==1 and r['locator']['row_number']==METRICS[r['metric']],'Source locator mismatch')
        require(r['operations_scope']==a['operations_scope_hint'],'Scope mismatch')
        require(r['original_unit'] in ('INR lakh','INR crore') and r['unit']=='INR crore','Unsupported units')
        h=r['header_evidence']; require(h['basis']=='Consolidated financial results' and h['period']=='Quarter ended' and h['period_end']==r['period_end'] and h['unit_header']==('₹ in lac' if r['original_unit']=='INR lakh' else '₹ in crore'),'Reference header mismatch')
        raw=number(r['original_value'],r['original_unit']); rv=Decimal(r['source_value']); cv=Decimal(b['candidate_value'])
        require(rv.is_finite() and cv.is_finite() and rv==raw/(100 if r['original_unit']=='INR lakh' else 1),'Invalid source normalization')
        require(b['normalized_value'] is not None and Decimal(b['normalized_value'])==cv,'Candidate normalization mismatch')
        original_unit_ok=f['source_unit']==r['original_unit']; normalized_unit_ok=b['unit_candidate']==r['unit']
        original_value_ok=number(f['raw_value'],f['source_unit'])==raw
        status='unit_mismatch' if not(original_unit_ok and normalized_unit_ok) else 'numeric_mismatch' if rv!=cv or not original_value_ok else 'exact_numeric_unit_match'
        results.append(dict(r,status=status,candidate_value=b['candidate_value'],candidate_unit=b['unit_candidate'],candidate_original_value=f['raw_value'],candidate_original_unit=f['source_unit'],original_value_match=original_value_ok,original_unit_match=original_unit_ok,approved_for_ingestion=False,review_flags=a['review_flags']))
    return results

def run(root,reference_file):
    base=root/'data/processed/extraction'; obs,groups,_=check_register(root,base/'unified_candidates_v1'); q,e,g=build_queue(obs,groups)
    old=base/'core_validation_v1'; require(q==load(old/'review_queue.json') and e==load(old/'private_candidate_comparison.json') and g==load(old/'coverage_gaps.json'),'Saved queue differs from recomputed register')
    ref=load(reference_file); require(ref['version']==VERSION and ref['queue_sha256']==file_hash(old/'review_queue.json') and ref['gaps_sha256']==file_hash(old/'coverage_gaps.json'),'Reference bound to different queue')
    refs=ref['readings']; hashes={}
    for r in refs:
        p=source_path('HDFCBANK',r['slot_id']); require(str(p)==r['source_path'],'Invalid reference path')
        if p not in hashes:hashes[p]=file_hash(root/p)
        require(hashes[p]==r['source_sha256'],'Source bytes changed: '+str(p))
    results=compare(q,e,refs,obs); counts=Counter(r['status'] for r in results)
    summary={'version':VERSION,'source_readings':len(results),'source_documents':len(hashes),'queued_compared':len(results),'exact_numeric_and_unit_candidate_matches':counts['exact_numeric_unit_match'],'comparison_match_rate':counts['exact_numeric_unit_match']/len(results),'statuses':dict(counts),'original_units':dict(Counter(r['original_unit'] for r in results)),'reference_sha256':file_hash(reference_file),'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    out=base/'core_source_review_hdfc_v1';out.mkdir(parents=True,exist_ok=True)
    for name,obj in [('comparison_results',results),('summary',summary)]:
        t=out/(name+'.tmp');t.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n');t.replace(out/(name+'.json'))
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable source terms permit local processing')
    root=a.root.resolve();print(json.dumps(run(root,root/'data/processed/extraction/core_validation_v1/hdfc_source_reference_v1.json'),indent=2));print('Output: data/processed/extraction/core_source_review_hdfc_v1')
if __name__=='__main__':main()
