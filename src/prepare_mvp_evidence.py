"""Prepare a frozen, local-only evidence proposal. Does not approve or ingest evidence."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=Path('data/processed/extraction')
OUT=BASE/'mvp_evidence_v1'
INPUTS={
 'quarterly':('core_reconciliation_v1/reconciled_candidates.json','151eb087ba83711fa4c816f9fbb28117db5c7add2ddf24d8047e077e69b8f324'),
 'annual':('annual_core_v1/current_candidates.json','c5ae259e4105f28fa4b05a7cb4ee17a510a88c0ba1a396e97096696e10526fa0'),
 'annual_review':('annual_quarterly_reconciliation_v1/annual_quarterly_review.json','a921a9a788a7a71f0262d8e079c09d717a9ed1a3fbde44987b1778f1f399e6b8'),
 'versions':('annual_core_v1/version_review.json','777a65d617aa0b15324ff48e9f26bbaf12641eeec9104e085812bb1c69ffcc2d'),
 'maruti':('bank_auto_versions_v1/comparative_versions.json','ea6a446d51cb1181aad23b5423b94e149238b1a7ae09caa60a6d8e00d4c0438f'),
 'conflicts':('core_reconciliation_v1/conflicts_retained.json','909d457b95e9efe5bcd961b6896b751509fface9cf137104ea09486bbd62cac8'),
 'narrative':('reviewed_narrative_v1/reviewed_passages.json','77fcd304149de580a3d929ef0039f67920ee31eb2b846ebbf1046e783342acc5'),
}
COUNTS={'quarterly':180,'annual':105,'annual_review':45,'versions':70,'maruti':6,'conflicts':34,'narrative':11}
TICKERS={'HDFCBANK','TCS','HINDUNILVR','RELIANCE','MARUTI'}

def require(ok,msg):
    if not ok: raise ValueError(msg)

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def content_digest(rows,kind):
    if kind=='narrative':
        for r in rows:
            require(isinstance(r['text'],str) and len(r['text'])==r['characters'] and hashlib.sha256(r['text'].encode()).hexdigest()==r['passage_sha256'],'Narrative text hash mismatch')
        rows=[{k:v for k,v in r.items() if k!='text'} for r in rows]
    return digest(rows)

def load_inputs(root):
    result={}
    for key,(path,h) in INPUTS.items():
        data=json.loads((root/BASE/path).read_text())
        require(isinstance(data,list) and len(data)==COUNTS[key],f'Unexpected coverage: {path}')
        require(content_digest(data,key)==h,'Reviewed input changed: '+path)
        result[key]=data
    return result

def verify_sources(root, rows):
    checked={}
    for r in rows:
        p=(root/r['source_path']).resolve()
        require(p.is_relative_to(root.resolve()) and p.is_file(),'Missing or unsafe source: '+str(p))
        if p not in checked:
            with p.open('rb') as f: checked[p]=hashlib.file_digest(f,'sha256').hexdigest()
        require(checked[p]==r['source_sha256'],'Source changed: '+str(p))
    return len(checked)

def proposal(data):
    for k,n in COUNTS.items(): require(len(data[k])==n,'Unexpected coverage: '+k)
    q,a,n=data['quarterly'],data['annual'],data['narrative']
    ids={r['reconciled_id'] for r in q}|{r['observation_id'] for r in a}|{r['passage_id'] for r in n}
    require(len(ids)==296,'Duplicate evidence IDs')
    require(all(r['approved_for_ingestion'] is False for r in q+a+n),'Unexpected approval')
    require(all(r['calculation_allowed'] is False for r in a+n) and all(r['cross_period_calculation_allowed'] is False and r['cross_company_comparison_allowed'] is False for r in q),'Unexpected calculation permission')
    holds=defaultdict(set)
    for r in q:
        if r['metric_mapping_status']!='exact_target_source_match': holds[r['reconciled_id']].add('provisional_metric_alias')
    for r in data['versions']:
        if r['numeric_status']=='different': holds[r['original_observation_id']].add('annual_reporting_version_difference')
    for r in data['maruti']: holds[r['original_record_id']].add('quarterly_reporting_version_difference')
    for r in data['annual_review']:
        if r['status'] in ('unresolved_numeric_difference','reporting_scope_mismatch'):
            holds[r['annual_observation_id']].add(r['status'])
            for x in r['quarters']: holds[x['reconciled_id']].add(r['status'])
        elif r['status'] not in ('original_numeric_agreement','metric_definition_mismatch','version_adjusted_agreement'):
            raise ValueError('Unknown annual reconciliation status')
    for c in data['conflicts']:
        if c['scope_status']!='in_scope': continue
        for r in q:
            if r['source_review'].get('observation_id') in c['observation_ids']:
                holds[r['reconciled_id']].add('unresolved_candidate_conflict')
    require(set(holds)<=ids,'Unknown held ID')
    records=[]
    for kind,rows,idkey in [('quarterly',q,'reconciled_id'),('annual',a,'observation_id'),('narrative',n,'passage_id')]:
        for r in rows:
            rid=r[idkey]; require(r['ticker'] in TICKERS,'Unknown ticker')
            reasons=sorted(holds.get(rid,set()))
            out=dict(evidence_id=rid,evidence_type=kind,ticker=r['ticker'],slot_id=r['slot_id'],source_path=r['source_path'],source_sha256=r['source_sha256'],basis=r['basis'],review_status='held_pending_resolution' if reasons else 'eligible_for_local_approval_review',hold_reasons=reasons,approved_for_local_retrieval=False,approved_for_ingestion=False,calculation_allowed=False,cross_period_calculation_allowed=False,cross_company_comparison_allowed=False,cloud_ingestion_allowed=False,independent_human_review=False,source_record=r)
            if kind=='narrative':
                require(r['status']=='source_reviewed_local_candidate','Unreviewed narrative')
                out.update(financial_year=r['financial_year'],topic=r['topic'],category=r['category'],locator={'format':'pdf','pdf_page':r['pdf_page']},allowed_mode='attributed_company_commentary_only')
            else:
                value=r['value'] if kind=='quarterly' else r['normalized_value']; unit=r['unit'] if kind=='quarterly' else r['normalized_unit']
                require(unit=='INR crore' and Decimal(value).is_finite(),'Invalid financial value or unit')
                out.update(metric=r['metric'],literal_metric=r.get('literal_metric',r['metric']),period_end=r['period_end'],duration_months=r['duration_months'],period_kind=r.get('period_kind','duration'),value=value,unit=unit,operations_scope=r['operations_scope'],reporting_version=r['reporting_version'],locator=r['locator'] if kind=='quarterly' else {'format':'pdf','pdf_page':r['pdf_page'],'column_number':r['source_column_number']},allowed_mode='exact_as_reported_lookup_only')
            records.append(out)
    return records

def summarize(records):
    return dict(version='mvp-evidence-proposal-v1',candidates=len(records),by_type=dict(Counter(r['evidence_type'] for r in records)),statuses=dict(Counter(r['review_status'] for r in records)),by_type_status={k:dict(Counter(r['review_status'] for r in records if r['evidence_type']==k)) for k in ('quarterly','annual','narrative')},by_company_status={k:dict(Counter(r['review_status'] for r in records if r['ticker']==k)) for k in sorted(TICKERS)},hold_reasons=dict(Counter(f for r in records for f in r['hold_reasons'])),approved_for_local_retrieval=0,approved_for_ingestion=0,verified_facts=0,calculation_allowed=0,cloud_ingestion_allowed=False,network_calls=0)

def run(root):
    data=load_inputs(root); records=proposal(data)
    checked=verify_sources(root,data['quarterly']+data['annual']+data['narrative'])
    require(checked==75,'Expected 75 source files')
    summary=summarize(records); summary['source_files_hash_checked']=checked
    out=root/OUT; out.mkdir(parents=True,exist_ok=True)
    queue=[{k:v for k,v in r.items() if k not in ('source_record','value')} for r in records]
    for name,obj in [('summary',summary),('review_queue',queue),('eligible_candidates',[r for r in records if not r['hold_reasons']]),('held_candidates',[r for r in records if r['hold_reasons']])]:
        p=out/(name+'.json'); tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n'); tmp.replace(p)
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--local-use-confirmed',action='store_true'); a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable terms permit local processing. This is not approval for retrieval or cloud ingestion.')
    print(json.dumps(run(ROOT),indent=2)); print('Output:',OUT)
