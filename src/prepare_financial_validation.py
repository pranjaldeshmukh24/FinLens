"""Prepare a blinded, local source-review queue for core quarterly metrics.
No financial values are approved. Missing or ambiguous targets are explicitly listed.
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from build_candidate_register import ROOT, INPUTS, VERSION, expected_slots, file_hash, obj_hash, group_candidates, load, require, fiscal, source_path

METRICS = {
    'TCS': ('revenue_from_operations', 'total_income', 'profit_for_period'),
    'RELIANCE': ('revenue_from_operations', 'total_income', 'profit_for_period'),
    'HDFCBANK': ('interest_earned', 'total_income', 'net_profit_attributable_to_group'),
    'MARUTI': ('revenue_from_operations', 'total_income', 'profit_for_period'),
    'HINDUNILVR': ('sale_of_products', 'total_income', 'profit_for_period'),
}
VERSION_OUT = 'core-quarter-review-v1'

def check_register(root, base):
    s=load(base/'summary.json'); obs=load(base/'observations.json'); groups=load(base/'groups.json'); conflicts=load(base/'conflict_review.json')
    require(s['version']==VERSION and s['verified_facts']==0 and s['cloud_ingestion_allowed'] is False,'Unexpected candidate summary')
    require(len(obs)==s['observations'] and len(groups)==s['groups'],'Register count mismatch')
    require(len({o['observation_id'] for o in obs})==len(obs),'Duplicate observation IDs')
    require(dict(Counter(o['group_key']['ticker'] for o in obs))==s['by_company'],'Company count mismatch')
    require(set(s['inputs'])==set(INPUTS),'Input coverage mismatch')
    for t,(folder,version) in INPUTS.items():
        p=base.parent/folder/('normalized_candidates.json' if t=='HINDUNILVR' else 'candidate_facts.json')
        require(s['inputs'][t]['version']==version and file_hash(p)==s['inputs'][t]['sha256'],f'Upstream input changed: {t}')
    hashes={}
    for o in obs:
        k=o['group_key']; f=o['source']; rel=o['source_path']; t=k['ticker']
        require(o['approved_for_ingestion'] is False and o['status']=='candidate_pending_review','Noncandidate input')
        require(o['group_id']==obj_hash(k),'Group key hash mismatch')
        require(Path(rel)==source_path(t,f['slot_id']),'Unexpected source path')
        require(o['observation_id']==f.get('candidate_id',obj_hash(f)),'Observation identity mismatch')
        require(o['source_sha256']==f['source_sha256'],'Source checksum metadata mismatch')
        if rel not in hashes: hashes[rel]=file_hash(root/rel)
        require(hashes[rel]==o['source_sha256'],f'Source file changed: {rel}')
        if t=='HINDUNILVR' and isinstance(f.get('unit_evidence'),dict):
            e=f['unit_evidence']; companion=Path(rel).parent.parent/'quarterly_results'/(f['slot_id']+'.pdf')
            require(Path(e['pdf_path'])==companion and e['xlsx_sha256']==hashes[rel],'Companion reference mismatch')
            cp=str(companion)
            if cp not in hashes: hashes[cp]=file_hash(root/companion)
            require(hashes[cp]==e['pdf_sha256'],'Companion changed')
    computed=group_candidates(obs)
    require(computed==groups,'Group register does not match observations')
    require(conflicts==[g for g in groups if g['status'] in ('conflicting_values','precision_artifact_candidate')],'Conflict register mismatch')
    return obs,groups,len(hashes)

def source_locator(f):
    if f.get('sheet'):
        require(f.get('value_cell') and f.get('label_cell'),'Missing spreadsheet locator')
        return {'format':'xlsx','sheet':f['sheet'],'value_cell':f['value_cell'],'label_cell':f['label_cell']}
    require(isinstance(f.get('pdf_page'),int) and f['pdf_page']>0,'Missing PDF page')
    column=f.get('column_index',f.get('source_column_number'))
    require(isinstance(column,int) and column>0,'Missing financial column')
    return {'format':'pdf','pdf_page':f['pdf_page'],'column_number':column,'row_number':f.get('source_row_number'),'row_bbox_pt_top_origin':f.get('row_bbox_pt_top_origin')}

def build_queue(obs,groups):
    by_id={g['group_id']:g for g in groups}; index=defaultdict(list)
    for o in obs:
        k=o['group_key']; f=o['source']; ticker=k['ticker']
        if k['statement_type']!='income_statement' or k['basis']!='consolidated' or k['period_kind']!='duration' or k['duration_months']!=3 or o['scope_status']!='in_scope': continue
        fy,q=fiscal(k['period_end'],3,'duration')
        if f['slot_id']!=f'{ticker}-{fy}-{q}-QR': continue # only original current-quarter column
        if o['canonical_metric'] in METRICS[ticker]: index[(ticker,f['slot_id'],o['canonical_metric'])].append(o)
    queue=[]; expected=[]; gaps=[]
    for ticker,metrics in METRICS.items():
        for slot in sorted(expected_slots(ticker)):
            for metric in metrics:
                rows=index[(ticker,slot,metric)]
                target={'ticker':ticker,'slot_id':slot,'metric':metric}
                if len(rows)!=1:
                    gaps.append(dict(target,status='missing_candidate' if not rows else 'ambiguous_candidates',observation_ids=[o['observation_id'] for o in rows]));continue
                o=rows[0]; k=o['group_key']; f=o['source']; g=by_id[o['group_id']]
                review_id=obj_hash({'version':VERSION_OUT,'observation_id':o['observation_id']})
                # No extracted value, original tokens, value-bearing lines or group values in the review packet.
                queue.append(dict(target,review_id=review_id,observation_id=o['observation_id'],source_path=o['source_path'],source_sha256=o['source_sha256'],locator=source_locator(f),label_hint=f.get('raw_label',f.get('source_label',metric)),period_end=k['period_end'],duration_months=3,basis='consolidated',operations_scope_hint=k['operations_scope'],group_status=g['status'],review_flags=o['review_flags'],review_status='pending_source_review'))
                expected.append({'review_id':review_id,'observation_id':o['observation_id'],'candidate_value':o['candidate_value'],'normalized_value':o['normalized_value'],'unit_candidate':o['unit_candidate'],'group_id':o['group_id'],'source_sha256':o['source_sha256']})
    return queue,expected,gaps

def run(root):
    base=root/'data/processed/extraction/unified_candidates_v1'; obs,groups,n_hash=check_register(root,base)
    queue,expected,gaps=build_queue(obs,groups)
    summary={'version':VERSION_OUT,'input_hashes':{n:file_hash(base/n) for n in ('summary.json','observations.json','groups.json','conflict_review.json')},'target_count':sum(len(v)*12 for v in METRICS.values()),'queued':len(queue),'gaps':len(gaps),'gap_status':dict(Counter(g['status'] for g in gaps)),'queued_by_company':dict(Counter(q['ticker'] for q in queue)),'gaps_by_company':dict(Counter(g['ticker'] for g in gaps)),'source_files_hash_checked':n_hash,'queued_with_unconfirmed_currency':sum('currency_unit_unconfirmed' in q['review_flags'] for q in queue),'queued_with_group_conflict':sum(q['group_status'] in ('conflicting_values','precision_artifact_candidate') for q in queue),'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    out=base.parent/'core_validation_v1';out.mkdir(parents=True,exist_ok=True)
    for name,obj in [('review_queue',queue),('private_candidate_comparison',expected),('coverage_gaps',gaps),('summary',summary)]:
        tmp=out/(name+'.tmp');tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n');tmp.replace(out/(name+'.json'))
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable source terms permit local processing')
    print(json.dumps(run(a.root.resolve()),indent=2));print('Output: data/processed/extraction/core_validation_v1')
if __name__=='__main__':main()
