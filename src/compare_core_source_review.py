"""Compare a frozen visual reference batch with local candidate observations; never approve facts."""
import argparse
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from build_candidate_register import ROOT, file_hash, load, require, fiscal, source_path
from prepare_financial_validation import check_register, build_queue

VERSION='core-source-review-tcs-reliance-v1'

def key(r): return (r['ticker'],r['slot_id'],r['metric'])

def compare(queue, expected, gaps, refs):
    q={key(r):r for r in queue}; g={key(r):r for r in gaps}; e={r['review_id']:r for r in expected}
    require(len(q)==len(queue) and len(g)==len(gaps) and not set(q)&set(g),'Invalid target set')
    require(len(e)==len(expected)==len(q),'Invalid comparison set')
    require(len({key(r) for r in refs})==len(refs),'Duplicate source reading')
    results=[]
    for r in refs:
        k=key(r); require(k in q or k in g,'Unknown reference target')
        require(r['basis']=='consolidated' and r['duration_months']==3 and r['unit']=='INR crore','Invalid reference metadata')
        fy,quarter=fiscal(r['period_end'],3,'duration'); require(r['slot_id']==f"{r['ticker']}-{fy}-{quarter}-QR",'Reference period mismatch')
        require(r['source_path']==str(source_path(r['ticker'],r['slot_id'])) and r['column_number']==1,'Reference source mismatch')
        rv=Decimal(r['source_value']); require(rv.is_finite(),'Invalid reference number')
        if k in g:
            require(r['review_id'] is None,'Gap must not have comparison ID')
            status='metric_definition_review' if r['semantic_status']=='proposed_equivalence_pending' else 'source_reading_only_missing_candidate'
            results.append(dict(r,status=status,candidate_value=None,approved_for_ingestion=False));continue
        a=q[k]; b=e[a['review_id']]
        require(r['semantic_status']=='exact_target','Unexpected metric equivalence for queued target')
        require(r['review_id']==a['review_id']==b['review_id'] and a['observation_id']==b['observation_id'],'Review identity mismatch')
        require(r['source_sha256']==a['source_sha256']==b['source_sha256'] and r['source_path']==a['source_path'],'Source identity mismatch')
        require(r['pdf_page']==a['locator']['pdf_page'] and r['column_number']==a['locator']['column_number'] and r['period_end']==a['period_end'],'Locator mismatch')
        v=Decimal(b['candidate_value']); require(v.is_finite(),'Nonfinite candidate')
        unit_ok=b['unit_candidate']==r['unit']
        confirmed=b['normalized_value'] is not None
        if confirmed: require(Decimal(b['normalized_value'])==v,'Normalized amount mismatch')
        status='numeric_mismatch' if v!=rv else 'unit_mismatch' if not unit_ok else 'numeric_match_unit_visually_corroborated' if not confirmed else 'exact_numeric_unit_match'
        results.append(dict(r,status=status,candidate_value=b['candidate_value'],candidate_unit=b['unit_candidate'],candidate_unit_previously_confirmed=confirmed,approved_for_ingestion=False))
    return results

def run(root, reference_file):
    base=root/'data/processed/extraction/unified_candidates_v1'; obs,groups,_=check_register(root,base)
    q,e,g=build_queue(obs,groups); old=base.parent/'core_validation_v1'
    require(q==load(old/'review_queue.json') and e==load(old/'private_candidate_comparison.json') and g==load(old/'coverage_gaps.json'),'Saved review queue differs from recomputed register')
    ref=load(reference_file); require(ref['version']==VERSION,'Unexpected reference version')
    require(ref['queue_sha256']==file_hash(old/'review_queue.json') and ref['gaps_sha256']==file_hash(old/'coverage_gaps.json'),'Source review was frozen against a different queue')
    refs=ref['readings']; hashes={}
    for r in refs:
        p=source_path(r['ticker'],r['slot_id']); require(str(p)==r['source_path'],'Invalid reference path')
        if p not in hashes: hashes[p]=file_hash(root/p)
        require(hashes[p]==r['source_sha256'],'Source bytes changed: '+str(p))
    results=compare(q,e,g,refs); counts=Counter(r['status'] for r in results)
    compared=sum(counts[s] for s in ('numeric_mismatch','unit_mismatch','numeric_match_unit_visually_corroborated','exact_numeric_unit_match'))
    exact=sum(counts[s] for s in ('numeric_match_unit_visually_corroborated','exact_numeric_unit_match'))
    summary={'version':VERSION,'source_readings':len(results),'source_documents':len(hashes),'queued_compared':compared,'exact_numeric_and_unit_candidate_matches':exact,'comparison_match_rate':exact/compared if compared else None,'statuses':dict(counts),'remaining_queued':len(q)-compared,'remaining_gaps_without_source_reading':len(g)-(len(results)-compared),'reference_sha256':file_hash(reference_file),'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    out=base.parent/'core_source_review_tcs_reliance_v1';out.mkdir(parents=True,exist_ok=True)
    for name,obj in [('comparison_results',results),('summary',summary)]:
        temp=out/(name+'.tmp');temp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n');temp.replace(out/(name+'.json'))
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable source terms permit local processing')
    root=a.root.resolve(); print(json.dumps(run(root,root/'data/processed/extraction/core_validation_v1/tcs_reliance_visual_reference_v1.json'),indent=2));print('Output: data/processed/extraction/core_source_review_tcs_reliance_v1')
if __name__=='__main__':main()
