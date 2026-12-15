"""Combine the five local candidate datasets without approving financial facts."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'cross-company-candidates-v1'
INPUTS = {
    'RELIANCE': ('reliance_income_v1', 'reliance-income-mapping-v1'),
    'TCS': ('tcs_income_v2', 'tcs-income-mapping-v2'),
    'HDFCBANK': ('hdfc_income_v1', 'hdfc-income-mapping-v1'),
    'MARUTI': ('maruti_income_v1', 'maruti-income-mapping-v1'),
    'HINDUNILVR': ('hul_normalized_v1', 'hul-normalized-v1'),
}
SCOPE = {'2023-24', '2024-25', '2025-26'}
TOLERANCE = Decimal('0.00000001')  # crore, HUL only; classification, never correction

def obj_hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()

def file_hash(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def load(path):
    return json.loads(path.read_text())

def fiscal(end, months, kind):
    d = date.fromisoformat(end)
    require(d.month in (3, 6, 9, 12) and d.day == {3:31, 6:30, 9:30, 12:31}[d.month], 'Invalid fiscal date')
    require((kind == 'duration' and months in (3,6,9,12)) or (kind == 'point_in_time' and months == 0), 'Invalid period kind/duration')
    if months in (6,9,12):
        require(d.month == {6:9,9:12,12:3}[months], 'Invalid duration/date pair')
    y = d.year - (d.month == 3)
    period = {6:'H1',9:'9M',12:'FY'}.get(months, {3:'Q4',6:'Q1',9:'Q2',12:'Q3'}[d.month])
    return f'{y}-{(y+1)%100:02d}', period

def decimal_text(value):
    v = Decimal(str(value))
    require(v.is_finite(), 'Nonfinite candidate value')
    if not v:return '0'
    text=format(v,'f')
    return text.rstrip('0').rstrip('.') if '.' in text else text

def expected_slots(ticker):
    return {f'{ticker}-{fy}-Q{q}-QR' for fy in SCOPE for q in range(1,5)}

def source_path(ticker, slot):
    require(slot in expected_slots(ticker), 'Unexpected source slot')
    fy = slot[len(ticker)+1:len(ticker)+8]
    excel = ticker == 'HINDUNILVR'
    return Path('data/raw') / ticker / fy / ('quarterly_results_excel' if excel else 'quarterly_results') / (slot + ('.xlsx' if excel else '.pdf'))

def convert(ticker, item, version):
    hul = ticker == 'HINDUNILVR'
    f = item['source'] if hul else item
    require(f['ticker'] == ticker and f['basis'] in ('consolidated','standalone'), 'Unexpected ticker/basis')
    require(f['status'] in ('candidate_pending_review','candidate_pending_validation') and f.get('approved_for_ingestion',False) is False, 'Noncandidate input')
    path = source_path(ticker,f['slot_id'])
    require(Path(f.get('source_path',str(path))) == path, 'Source path mismatch')
    if 'candidate_id' in f:
        require(f['candidate_id'] == obj_hash({k:v for k,v in f.items() if k != 'candidate_id'}), 'Candidate ID mismatch')
    value = decimal_text(f['value'])
    kind = f.get('period_kind','duration')
    fy, period = fiscal(f['period_end'], f['duration_months'], kind)
    require((fy,period) == (f['fy'],f['period']), 'Fiscal metadata mismatch')
    flags = set(f.get('flags',[])) | {'independent_financial_validation_pending','source_identity_review_pending'}
    if hul:
        key = item['group_key']
        require(item['status']=='candidate_pending_review' and item['approved_for_ingestion'] is False, 'HUL not candidate')
        require(item['group_id']==obj_hash(key) and item['observation_id']==f['candidate_id'], 'HUL group/observation ID mismatch')
        require(value==decimal_text(item['normalized_value']), 'HUL value mismatch')
        require(all(key[k]==f[k] for k in ('ticker','basis','period_end','duration_months','operations_scope','unit')), 'HUL key/source mismatch')
        require(key['period_kind']==kind and key['statement_type']==f.get('statement_type','income_statement') and key['measurement_role']==f.get('measurement_role','reported_value'), 'HUL period/role/type mismatch')
        require(item['scope_status']==('in_scope' if fy in SCOPE else 'outside_scope'), 'HUL scope mismatch')
        require(key['metric_identity']==item['canonical_metric'] if item['canonical_metric'] is not None else isinstance(key['metric_identity'],dict),'HUL metric mismatch')
        flags.update(item['review_flags'])
        metric=item['canonical_metric']
        evidence=item['unit_evidence_method']
    else:
        metric=f['metric']; unit=f['unit']
        if unit is None:
            require(ticker=='TCS' and f.get('unit_candidate')=='INR crore','Unexpected missing unit')
            flags.add('currency_unit_unconfirmed')
        key={'ticker':ticker,'statement_type':'income_statement','basis':f['basis'],'metric_identity':metric,'operations_scope':f.get('operations_scope','as_reported_unspecified'),'period_end':f['period_end'],'duration_months':f['duration_months'],'period_kind':kind,'measurement_role':'reported_value','unit':unit}
        evidence=f.get('unit_evidence',f.get('header_evidence',{}).get('unit_evidence','mapper_header_pending_review'))
        if f.get('extraction_route')=='visual_transcription_fallback':flags.add('visual_transcription_independent_review')
        if ticker=='HDFCBANK':flags.add('merger_comparability_review')
        if ticker=='MARUTI':flags.add('comparative_versions_review')
    require(key['unit'] in ('INR crore',None), 'Unsupported candidate unit')
    require(key['unit'] is not None or ticker=='TCS', 'Unexpected unknown unit')
    if key['unit'] is None:flags.add('currency_unit_unconfirmed')
    if key['operations_scope'] in ('as_reported_unspecified','as_reported_pending_review'):flags.add('operations_scope_review')
    oid=f.get('candidate_id',obj_hash(f))
    return {'observation_id':oid,'group_id':obj_hash(key),'group_key':key,'source_version':version,'source_path':str(path),'source_sha256':f['source_sha256'],'source':f,'normalized_value':value if key['unit'] is not None else None,'candidate_value':value,'unit_candidate':f.get('unit_candidate',key['unit']),'unit_evidence':evidence,'canonical_metric':metric,'scope_status':'in_scope' if fy in SCOPE else 'outside_scope','review_flags':sorted(flags),'approved_for_ingestion':False,'status':'candidate_pending_review'}

def group_candidates(observations):
    buckets=defaultdict(list)
    for o in observations:buckets[o['group_id']].append(o)
    groups=[]
    for gid,items in sorted(buckets.items()):
        key=items[0]['group_key']; values=sorted({x['candidate_value'] for x in items},key=Decimal)
        status='single_observation' if len(items)==1 else 'repeated_agreement'
        if len(values)>1:
            spread=Decimal(values[-1])-Decimal(values[0])
            status='precision_artifact_candidate' if key['ticker']=='HINDUNILVR' and key['unit']=='INR crore' and spread<=TOLERANCE else 'conflicting_values'
        groups.append({'group_id':gid,'key':key,'scope_status':items[0]['scope_status'],'status':status,'values':values,'observation_ids':[x['observation_id'] for x in items],'distinct_filings':len({x['source']['slot_id'] for x in items}),'review_flags':sorted({y for x in items for y in x['review_flags']}),'approved_for_ingestion':False})
    return groups

def run(root):
    base=root/'data/processed/extraction'; observations=[]; seen=set(); hashes={}; inputs={}
    for ticker,(folder,version) in INPUTS.items():
        hul=ticker=='HINDUNILVR'; directory=base/folder
        path=directory/('normalized_candidates.json' if hul else 'candidate_facts.json')
        summary=load(directory/'summary.json'); rows=load(path)
        require(summary['version']==version and summary['verified_facts']==0 and summary['cloud_ingestion_allowed'] is False,'Unexpected summary state')
        require(len(rows)==summary['observations' if hul else 'candidate_facts'],'Input count mismatch')
        if not hul:
            require(summary['documents']==12 and summary['status']=={'candidate_extracted':12},'Incomplete PDF mapping')
        else:
            upstream={}
            for name,digest in summary['input_hashes'].items():
                require(name in ('hul_structured_v1','hul_other_v2') and file_hash(base/name/'candidate_facts.json')==digest,'HUL upstream hash mismatch')
                for candidate in load(base/name/'candidate_facts.json'):
                    cid=candidate['candidate_id'];require(cid not in upstream,'Duplicate HUL upstream ID');upstream[cid]=candidate
            require(set(summary['input_hashes'])=={'hul_structured_v1','hul_other_v2'},'Missing HUL upstream input')
            require(len(upstream)==len(rows),'HUL upstream count mismatch')
        inputs[ticker]={'version':version,'count':len(rows),'sha256':file_hash(path)}
        slots=set()
        for item in rows:
            o=convert(ticker,item,version); f=o['source']; slots.add(f['slot_id'])
            if hul:require(upstream.get(o['observation_id'])==f,'HUL source candidate not in upstream inputs')
            rel=o['source_path']
            if rel not in hashes:hashes[rel]=file_hash(root/rel)
            require(hashes[rel]==o['source_sha256'],f'Source changed: {rel}')
            if hul and f.get('unit_evidence'):
                e=f['unit_evidence']; companion=Path(rel).parent.parent/'quarterly_results'/(f['slot_id']+'.pdf')
                require(Path(e['pdf_path'])==companion and e['xlsx_sha256']==hashes[rel],'HUL companion reference mismatch')
                if str(companion) not in hashes:hashes[str(companion)]=file_hash(root/companion)
                require(hashes[str(companion)]==e['pdf_sha256'],'HUL companion changed')
            require(o['observation_id'] not in seen,'Duplicate observation ID')
            seen.add(o['observation_id']);observations.append(o)
        require(slots==expected_slots(ticker),f'Incomplete slot coverage: {ticker}')
    groups=group_candidates(observations)
    review=[g for g in groups if g['status'] in ('conflicting_values','precision_artifact_candidate')]
    summary={'version':VERSION,'inputs':inputs,'observations':len(observations),'source_files_hash_checked':len(hashes),'by_company':dict(Counter(o['group_key']['ticker'] for o in observations)),'scope_observations':dict(Counter(o['scope_status'] for o in observations)),'groups':len(groups),'group_status':dict(Counter(g['status'] for g in groups)),'in_scope_group_status':dict(Counter(g['status'] for g in groups if g['scope_status']=='in_scope')),'unconfirmed_currency_observations':sum(o['normalized_value'] is None for o in observations),'review_flags':dict(Counter(f for o in observations for f in o['review_flags'])),'precision_tolerance_inr_crore':str(TOLERANCE),'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    out=base/'unified_candidates_v1';out.mkdir(parents=True,exist_ok=True)
    for name,obj in [('observations',observations),('groups',groups),('conflict_review',review),('summary',summary)]:
        tmp=out/(name+'.tmp');tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n');tmp.replace(out/(name+'.json'))
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable source terms permit local processing')
    print(json.dumps(run(a.root.resolve()),indent=2));print('Output: data/processed/extraction/unified_candidates_v1')
if __name__=='__main__':main()
