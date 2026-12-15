"""Local, fail-closed comparability review; never authorizes financial calculations."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = Path('data/processed/extraction/core_reconciliation_v1')
OUT = Path('data/processed/extraction/core_comparability_v1')
METRICS = {'TCS': {'revenue_from_operations','total_income','profit_for_period'},
           'RELIANCE': {'revenue_from_operations','total_income','profit_for_period'},
           'MARUTI': {'revenue_from_operations','total_income','profit_for_period'},
           'HINDUNILVR': {'sale_of_products','total_income','profit_for_period'},
           'HDFCBANK': {'interest_earned','total_income','net_profit_attributable_to_group'}}
PERIODS = [f'{y}-{m}' for y,m in [(2023,'06-30'),(2023,'09-30'),(2023,'12-31'),(2024,'03-31'),(2024,'06-30'),(2024,'09-30'),(2024,'12-31'),(2025,'03-31'),(2025,'06-30'),(2025,'09-30'),(2025,'12-31'),(2026,'03-31')]]

def require(ok, msg):
    if not ok: raise ValueError(msg)

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def read(p): return json.loads(p.read_text())

def num(x):
    v=Decimal(str(x)); require(v.is_finite(),'non-finite value'); return v

def verify(records, bridges, conflicts):
    expected={(t,m,p) for t,ms in METRICS.items() for m in ms for p in PERIODS}
    index={(r['ticker'],r['metric'],r['period_end']):r for r in records}
    require(len(records)==len(index)==180 and set(index)==expected,'Core target coverage changed')
    require(len({r['reconciled_id'] for r in records})==180,'Duplicate IDs')
    require(len({(r['source_path'],r['source_sha256']) for r in records})==60,'Unexpected source coverage')
    for r in records:
        require(all(r[k] is False for k in ('approved_for_ingestion','independent_human_review','cross_period_calculation_allowed','cross_company_comparison_allowed')),'Unexpected approval')
        require(r['unit']=='INR crore' and r['basis']=='consolidated' and r['duration_months']==3 and r['reporting_version']=='original_quarter_filing','Unexpected metadata')
        num(r['value'])
    alias={r['slot_id']:r for r in records if r['metric_mapping_status']=='provisional_filing_specific_alias'}
    profits={r['slot_id']:r for r in records if r['ticker']=='RELIANCE' and r['metric']=='profit_for_period'}
    require(len(alias)==len(bridges)==8 and set(alias)=={b['current_slot'] for b in bridges},'Alias/bridge coverage mismatch')
    for b in bridges:
        a=alias[b['current_slot']]; p=profits[b['prior_year_slot']]
        require(b['decision']=='provisional_filing_specific_alias' and b['checks_passed']==2 and b['comparative_column_number']==3,'Bridge metadata mismatch')
        require(PERIODS.index(a['period_end'])-PERIODS.index(p['period_end'])==4,'Bridge period mismatch')
        require(a['source_sha256']==b['current_source_sha256'] and p['source_sha256']==b['prior_source_sha256'],'Bridge source mismatch')
        require(num(a['value'])==num(b['current_value']) and num(p['value'])==num(b['prior_year_reported_value'])==num(b['prior_year_comparative_value']),'Bridge value mismatch')
    require(len(conflicts)==len({c['group_id'] for c in conflicts})==34,'Conflict coverage mismatch')
    require(Counter((c['scope_status'],c['status']) for c in conflicts)=={('in_scope','conflicting_values'):26,('in_scope','precision_artifact_candidate'):3,('outside_scope','conflicting_values'):5},'Conflict status changed')
    require(all(c['approved_for_ingestion'] is False for c in conflicts),'Conflict approved')
    return index

def assess(a,b,operation,bridge_pairs=frozenset()):
    hard=[]; review=['independent_financial_approval_pending']
    if a['metric']!=b['metric']: hard.append('different_metric_definitions')
    for k in ('unit','basis','duration_months'):
        if a[k]!=b[k]: hard.append('different_'+k)
    if a['reporting_version']!=b['reporting_version']: hard.append('different_reporting_versions')
    sa,sb=a['operations_scope'],b['operations_scope']
    if sa!=sb and 'continuing_operations' in (sa,sb): hard.append('continuing_vs_non_equivalent_scope')
    elif sa!=sb or 'as_reported_unspecified' in (sa,sb): review.append('operations_scope_not_established')
    t,u=a['ticker'],b['ticker']
    if operation in ('qoq','yoy'):
        if t!=u: hard.append('different_company_for_growth')
        delta=PERIODS.index(b['period_end'])-PERIODS.index(a['period_end'])
        if delta!=(1 if operation=='qoq' else 4): hard.append('wrong_period_interval')
        if t==u=='HDFCBANK':
            if a['period_end']=='2023-06-30' and b['period_end']>'2023-06-30': hard.append('hdfc_pre_post_merger_boundary')
            else: review.append('hdfc_merger_comparability_review')
        if t==u=='MARUTI': review.append('maruti_comparative_version_review')
        if num(a['value'])<=0: hard.append('nonpositive_growth_base')
    elif operation=='cross_company':
        if t==u or a['period_end']!=b['period_end']: hard.append('invalid_cross_company_pair')
        if 'HDFCBANK' in (t,u): hard.append('banking_vs_nonbank_definition')
        else: review.append('cross_company_definition_review')
    else: raise ValueError('Unknown operation')
    if any(r['metric_mapping_status']=='provisional_filing_specific_alias' for r in (a,b)):
        review.append('provisional_metric_alias')
    evidence=[]
    if (a['slot_id'],b['slot_id']) in bridge_pairs and t==u=='RELIANCE' and a['metric']==b['metric']=='profit_for_period':
        evidence.append('prior_year_profit_value_bridge_matched')
    if any(r.get('source_review',{}).get('group_status')=='precision_artifact_candidate' for r in (a,b)):
        review.append('precision_artifact_review')
    return {'operation':operation,'left_id':a['reconciled_id'],'right_id':b['reconciled_id'],'left_slot':a['slot_id'],'right_slot':b['slot_id'],'metric_left':a['metric'],'metric_right':b['metric'],'decision':'blocked' if hard else 'review_required','hard_reasons':sorted(set(hard)),'review_reasons':sorted(set(review)),'supporting_evidence':evidence,'execution_allowed':False}

def conflict_queue(conflicts):
    result=[]
    for c in conflicts:
        k=c['key']; vals=[num(v) for v in c['values']]; spread=max(vals)-min(vals)
        if c['scope_status']!='in_scope': route='outside_scope_retained'
        elif c['status']=='precision_artifact_candidate':
            require(k['unit']=='INR crore' and 0<spread<=Decimal('0.00000001'),'Precision candidate exceeds tolerance'); route='precision_review'
        elif k['statement_type']=='segment': route='segment_definition_notes_review'
        else: route='source_notes_and_measurement_review'
        result.append({'original_group':c,'spread_original_unit':str(spread),'route':route,'resolved':False,'approved_for_ingestion':False})
    return result

def build(records,bridges,conflicts):
    ix=verify(records,bridges,conflicts); bp={(b['prior_year_slot'],b['current_slot']) for b in bridges}; pairs=[]
    for t,ms in sorted(METRICS.items()):
        for m in sorted(ms):
            for op,lag in [('qoq',1),('yoy',4)]:
                for i in range(lag,len(PERIODS)):
                    pairs.append(assess(ix[t,m,PERIODS[i-lag]],ix[t,m,PERIODS[i]],op,bp))
    for p in PERIODS:
        for m in sorted(set.union(*METRICS.values())):
            for t,u in combinations(sorted(t for t,ms in METRICS.items() if m in ms),2):
                pairs.append(assess(ix[t,m,p],ix[u,m,p],'cross_company',bp))
    queue=conflict_queue(conflicts)
    summary={'version':'core-comparability-v1','records':len(records),'pair_counts':dict(Counter(p['operation'] for p in pairs)),'decisions':dict(Counter(p['decision'] for p in pairs)),'by_operation':{op:dict(Counter(p['decision'] for p in pairs if p['operation']==op)) for op in ('qoq','yoy','cross_company')},'hard_reason_counts':dict(Counter(r for p in pairs for r in p['hard_reasons'])),'profit_bridges_supported':sum(bool(p['supporting_evidence']) for p in pairs),'conflict_routes':dict(Counter(c['route'] for c in queue)),'execution_allowed':0,'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    return summary,pairs,queue

# Exact reviewed JSON content hashes, independent of whitespace/key order.
FROZEN = {'reconciled_candidates': '151eb087ba83711fa4c816f9fbb28117db5c7add2ddf24d8047e077e69b8f324', 'reliance_profit_bridges': '113b661ab80b14c7440008830b795dcc0a0962b17bb9023f39bea403de82a896', 'conflicts_retained': '909d457b95e9efe5bcd961b6896b751509fface9cf137104ea09486bbd62cac8'}

def run(root):
    names=['reconciled_candidates','reliance_profit_bridges','conflicts_retained']; data=[read(root/BASE/(n+'.json')) for n in names]
    for n,v in zip(names,data): require(digest(v)==FROZEN[n],'Reviewed input changed: '+n)
    summary,pairs,queue=build(*data); out=root/OUT; out.mkdir(parents=True,exist_ok=True)
    for name,value in [('summary',summary),('pair_review',pairs),('conflict_review_queue',queue)]:
        tmp=out/(name+'.tmp'); tmp.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n'); tmp.replace(out/(name+'.json'))
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--root',type=Path,default=ROOT); p.add_argument('--local-use-confirmed',action='store_true'); a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable terms permit local processing')
    print(json.dumps(run(a.root.resolve()),indent=2)); print('Output: '+str(OUT))
if __name__=='__main__': main()
