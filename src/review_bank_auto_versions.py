"""Checksum-bound evidence overlay; no approval or execution of financial comparisons."""
import argparse, hashlib, json
from collections import Counter
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=Path('data/processed/extraction/core_reconciliation_v1/reconciled_candidates.json')
REF=Path('datasets/private/bank_auto_version_evidence_v1.json')
OUT=Path('data/processed/extraction/bank_auto_versions_v1')

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def require(ok,message):
    if not ok: raise ValueError(message)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def build(records,ref,root):
    require(digest(records)==ref['register_digest'],'Changed reconciled register; review before rerun')
    rows=[r for r in records if r['ticker'] in ('HDFCBANK','MARUTI')]
    ix={(r['slot_id'],r['metric']):r for r in rows}
    require(len(rows)==len(ix)==72,'Unexpected record coverage')
    sources={r['source_path']:r['source_sha256'] for r in rows}
    require(len(sources)==24,'Unexpected source coverage')
    for path,h in sources.items():
        p=root/path
        require(p.is_file() and sha(p)==h,'Source missing or changed: '+path)
    for r in rows:
        require(r['unit']=='INR crore' and r['basis']=='consolidated' and r['duration_months']==3,'Unexpected metadata')
        require(all(r[k] is False for k in ('approved_for_ingestion','cross_period_calculation_allowed','cross_company_comparison_allowed','independent_human_review')),'Unexpected approval')
    byslot={r['slot_id']:r for r in rows}
    notes=[]
    for n in ref['notes']:
        r=byslot[n['slot_id']]; require(r['source_sha256']==n['source_sha256'],'Note checksum mismatch'); notes.append(dict(n,source_path=r['source_path']))
    revised=[]
    for v in ref['comparatives']:
        r=ix[v['original_slot'],v['metric']]; s=byslot[v['comparative_slot']]
        require(r['source_sha256']==v['original_sha256'] and s['source_sha256']==v['comparative_sha256'],'Comparative checksum mismatch')
        old=Decimal(v['original_million'])/10; new=Decimal(v['comparative_million'])/10
        require(old==Decimal(r['value']),'Original source value mismatch')
        require(old!=new,'Expected changed value')
        revised.append(dict(v,original_record_id=r['reconciled_id'],period_end=r['period_end'],basis='consolidated',duration_months=3,original_crore=str(old),comparative_crore=str(new),delta_crore=str(new-old),original_source_path=r['source_path'],comparative_source_path=s['source_path'],reporting_version='subsequent_comparative_after_common_control_acquisition',approved_for_ingestion=False,calculation_allowed=False,independent_human_review=False))
    require(len(revised)==6 and len({(v['original_slot'],v['metric']) for v in revised})==6,'Unexpected comparative coverage')
    pairs=[]
    for t in ('HDFCBANK','MARUTI'):
        for metric in sorted({r['metric'] for r in rows if r['ticker']==t}):
            series=sorted((r for r in rows if r['ticker']==t and r['metric']==metric),key=lambda r:r['period_end'])
            require(len(series)==12,'Unexpected series length')
            for op,lag in [('qoq',1),('yoy',4)]:
                for i in range(lag,12):
                    a,b=series[i-lag],series[i]; left,right=a['period_end'],b['period_end']; reasons=[]
                    if t=='HDFCBANK':
                        if left<'2023-07-01'<=right: reasons.append('hdfc_merger_boundary_confirmed')
                        if left<'2024-04-01'<=right and metric in ('total_income','net_profit_attributable_to_group'): reasons.append('investment_accounting_change_review')
                    else:
                        if left<'2023-11-24'<=right: reasons.append('smg_common_control_acquisition_version_boundary')
                    pairs.append({'ticker':t,'metric':metric,'operation':op,'left_id':a['reconciled_id'],'right_id':b['reconciled_id'],'left_period':left,'right_period':right,'evidence_flags':reasons,'execution_allowed':False,'decision':'blocked' if 'hdfc_merger_boundary_confirmed' in reasons else 'review_required'})
    summary={'version':'bank-auto-versions-v1','records':len(rows),'source_files_hash_checked':len(sources),'note_references':len(notes),'changed_comparative_candidates':len(revised),'pairs_reviewed':len(pairs),'evidence_flags':dict(Counter(f for p in pairs for f in p['evidence_flags'])),'decisions':dict(Counter(p['decision'] for p in pairs)),'execution_allowed':0,'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    return summary,notes,revised,pairs

def main():
    p=argparse.ArgumentParser(); p.add_argument('--local-use-confirmed',action='store_true'); a=p.parse_args()
    if not a.local_use_confirmed:p.error('Local use confirmation required')
    records=json.loads((ROOT/BASE).read_text()); ref=json.loads((ROOT/REF).read_text()); result=build(records,ref,ROOT)
    dest=ROOT/OUT; dest.mkdir(parents=True,exist_ok=True)
    for name,obj in zip(('summary','note_evidence','comparative_versions','pair_evidence'),result): (dest/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
    print(json.dumps(result[0],indent=2)); print('Output:',OUT)
if __name__=='__main__':main()
