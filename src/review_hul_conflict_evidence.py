"""Source-bound HUL conflict evidence review. No approvals or changes to original records."""
import argparse, hashlib, json, re
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
BASE=Path('data/processed/extraction')
QUEUE_HASH='bb813453c2ac295743013fea55e87bd1c1f06aa7bb68ad372a6de1c852dd3039'
BOUNDARY='HINDUNILVR-2025-26-Q3-QR'
NOTES=[
 ('2024-25','Q4','b29468bb00a5f373b95c1ea4d1b5ec36c7d52ae2a3a3631bef67f106e2d6bb39',[10,20],'Proposed ice cream demerger subject to approvals.'),
 ('2025-26','Q2','c51e9c6b4cd3bab301dece9e3eb45a2bb1aa272698bc213d81ab2eee98846a82',[10,17],'Scheme remained subject to approvals.'),
 ('2025-26','Q3','8e92c5eb52ec9ba1c01bfafb7389f8b5e19498619232df3c11237ecdab49541e',[7,13],'Note 7: effective 1 December 2025; Ice Cream results from 1 April 2024 to 30 November 2025 disclosed as discontinued operations.'),
 ('2025-26','Q4','2ba594fddeca6fa564a1a8af295cc75c0e98313bc723a043a4d7a1c2ae594eb0',[41],'Consolidated segment presentation states figures exclude Ice Cream for the full reporting period.')]
def require(ok,msg):
    if not ok: raise ValueError(msg)
def read(p):return json.loads(p.read_text())
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def num(v):
    d=Decimal(str(v));require(d.is_finite(),'Nonfinite value');return d
def display_integer(v):return num(v).quantize(Decimal('1'),rounding=ROUND_HALF_UP)
def integer_format(fmt):
    return '#,##0' in fmt and not re.search(r'0\.[0#?]',fmt.split(';')[0])
def classify(entry,cells):
    g=entry['original_group'];k=g['key'];route=entry['route'];vals={num(c['value']) for c in cells};spread=max(vals)-min(vals)
    if route=='outside_scope_retained':return 'outside_scope_retained',None
    if route=='precision_review':
        require(k['unit']=='INR crore' and 0<spread<=Decimal('0.00000001'),'Precision spread changed')
        require(all(integer_format(c['number_format']) for c in cells),'Unexpected display format')
        require(len({display_integer(v) for v in vals})==1,'Precision display mismatch')
        return 'display_equivalent_precision_candidate',str(display_integer(next(iter(vals))))
    if route=='segment_definition_notes_review':
        require(k['metric_identity']['label']=='- foods','Unexpected segment')
        old={num(c['value']) for c in cells if c['slot_id']<BOUNDARY};new={num(c['value']) for c in cells if c['slot_id']>=BOUNDARY}
        require(len(old)==len(new)==1 and old!=new,'Version split not supported')
        return 'demerger_scope_split_supported_pending_review',None
    require(route=='source_notes_and_measurement_review','Unknown route')
    if k['statement_type']=='balance_sheet':return 'liability_reclassification_pattern_pending_notes',None
    if k['statement_type']=='income_statement' and k['metric_identity']=='total_expenses':
        require(all(integer_format(c['number_format']) for c in cells) and len({display_integer(v) for v in vals})==1,'Display rounding pattern changed')
        return 'same_display_different_stored_value_pending_review',None
    return 'unresolved_measurement_difference',None

def run(root):
    queue=read(root/BASE/'core_comparability_v1/conflict_review_queue.json');require(digest(queue)==QUEUE_HASH,'Conflict queue changed: review before continuing')
    rows=read(root/BASE/'unified_candidates_v1/observations.json');idx={r['observation_id']:r for r in rows};require(len(idx)==len(rows),'Duplicate observation IDs')
    notes=[]
    for fy,q,h,pages,description in NOTES:
        rel=Path('data/raw/HINDUNILVR')/fy/'quarterly_results'/f'HINDUNILVR-{fy}-{q}-QR.pdf';require(sha(root/rel)==h,'Reviewed PDF changed: '+str(rel));notes.append({'source_path':str(rel),'sha256':h,'pdf_pages':pages,'reviewed_note_summary':description,'method':'frozen_source_note_review'})
    out=[];cache={}; seen=set()
    try:
        for entry in queue:
            g=entry['original_group'];cells=[];require(not entry['resolved'] and not entry['approved_for_ingestion'],'Unexpected approval')
            for i in g['observation_ids']:
                require(i not in seen,'Duplicate conflict observation');seen.add(i);o=idx[i];f=o['source'];require(o['group_id']==g['group_id'] and o['group_key']==g['key'] and o['approved_for_ingestion'] is False,'Observation metadata mismatch')
                require(hashlib.sha256(json.dumps({k:v for k,v in f.items() if k!='candidate_id'},sort_keys=True).encode()).hexdigest()==i,'Candidate ID mismatch')
                rel=Path(o['source_path']);expected=Path('data/raw/HINDUNILVR')/f['slot_id'].split('-',1)[1][:7]/'quarterly_results_excel'/(f['slot_id']+'.xlsx');require(rel==expected and f['source_path']==str(rel),'Unexpected source path')
                if rel not in cache:cache[rel]=(sha(root/rel),load_workbook(root/rel,data_only=False,keep_links=False))
                h,w=cache[rel];require(h==o['source_sha256']==f['source_sha256'],'Workbook hash mismatch');ws=w[f['sheet']];c=ws[f['value_cell']];label=ws[f['label_cell']];require(c.row==label.row and str(label.value)==f['raw_label'],'Cell label mismatch')
                require(c.data_type=='n' and num(c.value)==num(f['value'])==num(o['candidate_value']),'Cell value mismatch')
                cells.append({'observation_id':i,'slot_id':f['slot_id'],'source_path':str(rel),'source_sha256':h,'sheet':f['sheet'],'value_cell':c.coordinate,'label_cell':label.coordinate,'value':str(c.value),'number_format':c.number_format,'filing_phase':'before_demerger_reporting' if f['slot_id']<BOUNDARY else 'after_demerger_reporting'})
            require({num(c['value']) for c in cells}=={num(v) for v in g['values']},'Group value mismatch')
            category,display=classify(entry,cells)
            out.append({'original_queue_entry':entry,'source_cells':cells,'evidence_category':category,'display_value_candidate':display,'resolved':False,'approved_for_ingestion':False,'calculation_allowed':False})
    finally:
        for _,w in cache.values():w.close()
    # Check direction and offset using original filing vs latest reviewed comparison.
    liability={}
    for x in out:
        if x['evidence_category']!='liability_reclassification_pattern_pending_notes':continue
        k=x['original_queue_entry']['original_group']['key'];m=k['metric_identity'];name=m if isinstance(m,str) else 'other_'+m['section'][1].replace('-','_').replace(' ','_')
        cs=sorted(x['source_cells'],key=lambda c:c['slot_id']);liability[name]=str(num(cs[-1]['value'])-num(cs[0]['value']))
    require(liability=={'total_current_liabilities':'3','other_non_current_liabilities':'-3','other_current_liabilities':'3','total_noncurrent_liabilities':'-3'},'Liability pattern changed')
    summary={'version':'hul-conflict-evidence-v1','groups':len(out),'source_observations_matched':len(seen),'workbooks_hash_checked':len(cache),'note_pdfs_hash_checked':len(notes),'categories':dict(Counter(x['evidence_category'] for x in out)),'liability_deltas_crore':liability,'resolved_groups':0,'execution_allowed':0,'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    target=root/BASE/'hul_conflict_evidence_v1';target.mkdir(parents=True,exist_ok=True)
    for name,obj in [('summary',summary),('evidence_review',out),('source_notes',notes)]:
        p=target/(name+'.json');tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n');tmp.replace(p)
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable source terms permit local processing')
    print(json.dumps(run(a.root.resolve()),indent=2));print('Output: data/processed/extraction/hul_conflict_evidence_v1')
if __name__=='__main__':main()
