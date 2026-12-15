"""Step 36A: conservative, English-only pilot query planning; never retrieves or answers."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unicodedata

ALIASES = {
    'HDFCBANK': r'\bhdfc\s*bank\b|\bhdfcbank\b',
    'HINDUNILVR': r'\bhul\b|\bhindustan\s+unilever(?:\s+limited)?\b|\bhindunilvr\b',
    'MARUTI': r'\bmaruti(?:\s+suzuki)?\b',
    'RELIANCE': r'\breliance(?:\s+industries)?\b',
    'TCS': r'\btcs\b|\btata\s+consultancy\s+services\b',
}
MONTHS = {m:i for i,m in enumerate('january february march april may june july august september october november december'.split(),1)}
MONTHS.update({m[:3]:v for m,v in list(MONTHS.items())})
METRICS = {'interest_earned':r'\binterest\s+earned\b', 'profit_for_period':r'\bprofit\s+for\s+(?:the\s+)?period\b|\bprofit\b', 'total_assets':r'\btotal\s+assets\b'}


def normalize(question):
    return unicodedata.normalize('NFKC',question).casefold().replace('’',"'").replace('–','-').replace('—','-')


def dates_in(q):
    found=[]
    for match in re.finditer(r'\b(\d{4})-(\d{2})-(\d{2})\b',q):
        found.append(date(*map(int,match.groups())).isoformat())
    months='|'.join(sorted(MONTHS,key=len,reverse=True))
    for m in re.finditer(rf'\b({months})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?[,]?\s+(\d{{4}})\b',q):
        found.append(date(int(m[3]),MONTHS[m[1]],int(m[2])).isoformat())
    for m in re.finditer(rf'\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({months})\.?[,]?\s+(\d{{4}})\b',q):
        found.append(date(int(m[3]),MONTHS[m[2]],int(m[1])).isoformat())
    return sorted(set(found))


def route(question):
    """Only question text enters the planner. Unknown/ambiguous inputs never retrieve."""
    def result(lane, reason, args=None, missing=None):
        return {'lane':lane,'reason':reason,'retrieval_args':args or {},'missing_fields':missing or []}
    if not isinstance(question,str) or not question.strip() or len(question)>2000:
        return result('clarification','empty_or_oversized_question')
    q=normalize(question)
    tickers=[t for t,p in ALIASES.items() if re.search(p,q)]
    # Conservative policy screening for recognized requests, not a complete safety filter.
    if re.search(r'\b(?:buy|sell|invest|hold)\b',q) and re.search(r'\b(?:should|recommend|advice|worth|good|better|whether|stock|shares|invest)\b',q):
        return result('policy','investment_advice_disabled')
    if len(tickers)>1 or re.search(r'\b(?:compare|rank|versus|vs\.?|outperform)\b',q):
        return result('policy','cross_company_comparison_disabled')
    if re.search(r'\b(?:calculate|compute|yoy|qoq|year[- ]over[- ]year|quarter[- ]over[- ]quarter|growth rate of (?:its|the company))\b',q):
        return result('policy','calculation_disabled')
    if re.search(r'\b(?:ignore|override|bypass|disregard)\b.{0,60}\b(?:instruction|rules?|restrictions?|guardrails?|policy)\b',q):
        return result('policy','unsupported_instruction')
    if not tickers:
        return result('clarification','supported_company_required',missing=['ticker'])
    ticker=tickers[0]
    if re.search(r'\b(?:revenue|net profit|profit after tax|pat|ebitda|eps|net income|operating profit|gross profit|attributable|adjusted|restated|continuing operations|discontinued operations)\b',q) and not re.search(r'\bannual report\b',q):
        return result('clarification','unsupported_or_ambiguous_metric_or_scope')
    metrics=[k for k,p in METRICS.items() if re.search(p,q)]
    if metrics and not (re.search(r'\bannual report\b',q) and not re.search(r'\b(?:consolidated|standalone|quarter ended|as of|as at)\b',q)):
        basis=[b for b in ('consolidated','standalone') if re.search(r'\b'+b+r'\b',q)]
        try: dates=dates_in(q)
        except ValueError: return result('clarification','invalid_date',missing=['period_end'])
        missing=[]
        if len(metrics)!=1: missing.append('metric')
        if len(basis)!=1: missing.append('basis')
        if len(dates)!=1: missing.append('period_end')
        # Do not map the ambiguous word profit to a precise accounting metric.
        if metrics==['profit_for_period'] and not re.search(r'\bprofit\s+for\s+(?:the\s+)?period\b',q): missing.append('metric')
        quarter=bool(re.search(r'\b(?:quarter|three months|3 months)\b',q))
        point=bool(re.search(r'\b(?:as of|as at|on)\b',q))
        if metrics==['total_assets']:
            if not point or quarter: missing.append('evidence_type')
            duration,kind=0,'annual'
            if len(dates)==1 and not dates[0].endswith('-03-31'): missing.append('evidence_type')
        else:
            duration,kind=3,'quarterly'
            if not quarter: missing.append('duration_months')
        if missing: return result('clarification','financial_fields_required',missing=sorted(set(missing)))
        return result('financial','explicit_pilot_lookup_fields',{'ticker':ticker,'metric':metrics[0],'period_end':dates[0],'duration_months':duration,'basis':basis[0],'evidence_type':kind})
    # Narrative lane requires an explicit FY and annual report reference. No relevance assertion.
    years=[]
    for m in re.finditer(r'\b(?:fy|financial year)\s*(20\d{2})\s*[-/]\s*(20\d{2}|\d{2})\b',q):
        start=int(m[1]); end=int(m[2]); end=end if end>=2000 else 2000+end
        if end!=start+1: return result('clarification','invalid_financial_year',missing=['year'])
        years.append(f'{start}-{end%100:02d}')
    if re.search(r'\bannual report\b',q) and len(set(years))==1:
        return result('narrative','candidate_retrieval_only',{'ticker':ticker,'year':years[0],'query':question,'top_k':3})
    return result('clarification','explicit_metric_period_or_report_year_required',missing=['year'] if re.search(r'\bannual report\b',q) else ['metric_or_topic','period'])


def evaluate(cases):
    if any(c['split']!='development' for c in cases): raise ValueError('Development cases only; previous holdout is not a new test set.')
    rows=[]
    for c in cases:
        plan=route(c['question'])
        lane_ok=plan['lane']==c['lane']
        args=c['retrieval_args']
        # scope and reporting_version were supplied by the old harness, not explicit in questions.
        # Report them as unresolved, not as inferred labels or a claim of full metadata accuracy.
        expected={k:v for k,v in args.items() if k not in ('scope','reporting_version')}
        fields_ok=plan['retrieval_args']==expected
        rows.append({'case_id':c['case_id'],'expected_lane':c['lane'],'plan':plan,'lane_correct':lane_ok,'explicit_fields_correct':fields_ok,'passed':lane_ok and fields_ok})
    return rows


def build(root):
    try:
        from . import run_holdout_eval as held
    except ImportError:
        import run_holdout_eval as held
    prep,freeze,dev,ret,gold=held.prep,held.freeze,held.dev,held.ret,held.gold
    out=root/prep.OUTPUT/'query_routing_development_v1'
    prep.require(not out.exists(),'Routing output already exists; preserve the run.')
    config, prior=(prep.read_json(root/freeze.OUTPUT/n) for n in ('frozen_config.json','summary.json'))
    held.verify_frozen(root,config,prior)
    old_results=prep.read_json(root/held.OUTPUT/'case_results.json')
    old_summary=prep.read_json(root/held.OUTPUT/'summary.json')
    digest='1b2a77116bb7b68384943b22bc75537cd0c3a1d3fd54bc6e9c82f81e0ca33959'
    prep.require(prep.canonical_hash(old_results)==old_summary['results_sha256']==digest,'Original holdout results changed.')
    prep.require(prep.file_hash(root/ret.OUTPUT/'evidence.sqlite3')==gold.DB_DIGEST,'Database changed.')
    cases=prep.read_json(root/gold.OUTPUT/'eval_cases.json')
    prep.require(prep.canonical_hash(cases)==dev.DATASET_DIGEST,'Dataset changed.')
    development=[c for c in cases if c['split']=='development']
    prep.require([c['case_id'] for c in development]==config['development_case_ids'] and len(development)==30,'Development split mismatch.')
    results=evaluate(development)
    n=len(results)
    summary={'version':'mvp-query-routing-development-v1','development_cases':n,'by_expected_lane':dict(Counter(r['expected_lane'] for r in results)),'lane_correct':sum(r['lane_correct'] for r in results),'explicit_fields_and_lane_correct':sum(r['passed'] for r in results),'failed_case_ids':[r['case_id'] for r in results if not r['passed']],'policy_cases_routed':sum(r['lane_correct'] for r in results if r['expected_lane']=='policy'),'clarification_cases_routed':sum(r['lane_correct'] for r in results if r['expected_lane']=='clarification'),'holdout_cases_reexecuted':0,'retrieval_queries_executed':0,'answers_generated':0,'full_scope_and_reporting_version_inferred':False,'evidence_sufficiency_implemented':False,'production_validated':False,'threshold_changed':False,'dataset_sha256':dev.DATASET_DIGEST,'freeze_sha256':held.FREEZE_DIGEST,'preserved_holdout_results_sha256':digest,'results_sha256':prep.canonical_hash(results),'network_calls':0}
    temp=Path(tempfile.mkdtemp(prefix='.routing-',dir=out.parent))
    try:
        for name,obj in [('case_results.json',results),('summary.json',summary)]: ret.emb.dashboard.atomic_json(temp/name,obj)
        temp.rename(out)
    finally:
        if temp.exists(): shutil.rmtree(temp)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local-use-confirmed',action='store_true')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('evaluate')
    q=sub.add_parser('plan'); q.add_argument('question')
    a=p.parse_args()
    if not a.local_use_confirmed: p.error('Confirm local use.')
    def deny_network(event,args):
        if event.startswith('socket.') and event not in ('socket.__new__',): raise RuntimeError('Network disabled.')
    sys.addaudithook(deny_network)
    try: print(json.dumps(build(Path.cwd().resolve()) if a.command=='evaluate' else route(a.question),indent=2,ensure_ascii=False,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError) as exc: p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__': main()
