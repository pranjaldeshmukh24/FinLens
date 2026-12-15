"""38C.1: aggregate-only consolidated evaluation report, without inference or serving changes."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import json, os, sys
try:
    from . import build_eval_dashboard as hist, evaluate_research_release as ev
except ImportError:
    import build_eval_dashboard as hist, evaluate_research_release as ev
m, prep = ev.m, ev.prep
OUT = prep.OUTPUT / 'consolidated_eval_dashboard_v1'
# Preserve the first final challenge run, not the best subsequent run.
RUN = '20261215T090452677662Z'
AUTH = '16d4a8b294d5ee125db7850f7cd417432dae00ed81ad9240b6133d1c98f825ad'
SERVING = '49f9484dea9ee2a49240f90cc7a5d535ae733839ee2e2516582d1982b25d8187'
EVAL = '3afd704833e80d534796101d6510dbe5b1cf20f824bdeba63316aff4403bb28e'
DATA = '7a51224388a145a605cd906a95d2448f764b50ec521d223302e84f7848385fbb'

def validate_final(s):
    require=prep.require
    require(s['dataset_sha256']==DATA==prep.canonical_hash(ev.CASES),'Challenge dataset mismatch.')
    for key,val in [('authorization_sha256',AUTH),('serving_code_sha256',SERVING),('evaluation_code_sha256',EVAL)]:
        require(s[key]==val,'Challenge provenance mismatch: '+key)
    rows=s['checks'];require(len(rows)==25,'Challenge case count mismatch.')
    allowed=ev.ANSWERS|ev.NONANSWER
    for i,r in enumerate(rows,1):
        expected=ev.CASES[i-1][1] if i<=len(ev.CASES) else 'clarify'
        require(r['test']==i and r['expected']==expected and r['actual'] in allowed,'Challenge row mismatch.')
        require(r['checks'] and all(type(v) is bool for v in r['checks'].values()) and r['passed']==all(r['checks'].values()),'Invalid check results.')
        require(r['unexpected_answer']==(expected not in ev.ANSWERS and r['actual'] in ev.ANSWERS),'Unexpected-answer flag mismatch.')
    recomputed=ev.summarize(rows)
    require(all(s[k]==v for k,v in recomputed.items()),'Challenge totals inconsistent.')
    require((s['passed'],s['failed_tests'],s['unexpected_answers'])==(22,[7,8,9],0),'First challenge run differs from recorded result.')
    return {k:s[k] for k in ('cases','passed','answerable_cases','answerable_passed','nonanswer_cases','nonanswer_passed','unexpected_answers','failed_tests','all_checks_passed')}

def stages(root):
    def read(folder):return prep.read_json(root/prep.OUTPUT/folder/'summary.json')
    d=read('offline_eval_development_v1');h=read('offline_eval_holdout_v1');r=read('query_routing_development_v1');s=read('evidence_sufficiency_replay_v1');a=read('local_answer_development_v1');x=read('local_answer_extractive_v2');f=read('fresh_answer_eval_results_v1');q=read('query_understanding_experiment_v1');n=read('narrative_sufficiency_experiment_v1');c=read('reader_candidate_experiment_v1')
    return [
      ['35A','Retrieval development',d['metrics']['financial_passed']+d['development_gate_metrics']['relevant_accepted']+d['development_gate_metrics']['negative_rejected'],d['retrieval_cases_executed'],'Calibration/development only'],
      ['35C','Frozen retrieval holdout',h['metrics']['financial_passed']+h['holdout_gate_metrics']['relevant_accepted']+h['holdout_gate_metrics']['negative_rejected'],h['retrieval_cases_executed'],'Two irrelevant narrative candidates accepted'],
      ['36A','Query routing',r['explicit_fields_and_lane_correct'],r['development_cases'],'Explicit fields; no answers generated'],
      ['36B','Evidence sufficiency replay',s['development_replay']['passed']+s['historical_holdout_regression']['passed'],s['development_replay']['cases']+s['historical_holdout_regression']['cases'],'Known narrative cases; not fresh holdout'],
      ['36C','Grounded answer development',a['passed'],a['development_cases'],'LLM exact extracts accepted: 0/6; deterministic fallback'],
      ['36C.2','Extractive baseline',x['passed'],x['development_cases'],'Same development set; zero generation calls'],
      ['36D','Fresh baseline answer challenge',f['passed'],f['cases'],'16 unnecessary abstentions'],
      ['36E.1','Deterministic query anchors',q['anchor_correct'],q['cases'],'Planning only; baseline 11/17, hybrid 12/17'],
      ['36E.2','LLM narrative sentence selection',n['model_candidate_selection_correct'],n['cases'],'Selection only; one unsupported selection'],
      ['36E.3A','Integrated reader regression',sum(c[k]['passed'] for k in ('challenge_regression','development_regression','historical_holdout_regression')),sum(c[k]['cases'] for k in ('challenge_regression','development_regression','historical_holdout_regression')),'Known cases; not independent validation']]

def collect(root):
    prep.require(prep.file_hash(Path(m.__file__))==SERVING and prep.file_hash(Path(ev.__file__))==EVAL,'Serving/evaluation version changed.')
    p,a=m.calc.authorization(root);prep.require(prep.canonical_hash(a)==AUTH,'Authorization changed.')
    final=validate_final(prep.read_json(root/ev.OUT/RUN/'summary.json'))
    historical=hist.collect(root)
    with closing(m.shadow.connect(root/m.DB)) as db:
        db.execute('BEGIN');latest=m.report(db)
    # Only aggregate counts, no event IDs, raw answers, source paths or values.
    route_names={'authorized_pair','unsupported_operation','context_clarification','single_lookup_shadow'}
    prep.require(set(latest['routes'])<=route_names and set(latest['statuses'])<=ev.ANSWERS|ev.NONANSWER,'Unknown route or status.')
    prep.require(sum(latest['routes'].values())==sum(latest['statuses'].values())==latest['turns'],'Usage totals mismatch.')
    arithmetic=m.calc.check(p,a)
    return {'version':'step38c1_consolidated_dashboard_v1','generated_at':datetime.now(timezone.utc).isoformat(),'historical':historical,'stages':stages(root),'final':final,'latest':latest,'arithmetic':{k:arithmetic[k] for k in ('cases','passed','authorized_pairs')},'reported_diagnostics':{'software_passed':659,'software_cases':659,'remediation_before':7,'remediation_after':12,'remediation_cases':12,'integration_pair_passed':12,'integration_single_passed':12,'integration_cases_each':12,'browser_smoke_passed':6,'browser_smoke_cases':6,'browser_checks_confirmed':3,'browser_checks_total':3,'source':'Owner-shared terminal output and UAT confirmation, December 15, 2026; not re-executed by this report.'},'production_validated':False,'candidate_release_authorized':False,'judge_release_authorized':False,'raw_content_in_report':False}

def render(d):
    e=hist.escape; t=hist.table; metric=hist.metric; ratio=hist.ratio
    f=d['final']; h=d['historical']; l=d['latest']; a=d['arithmetic']; k=d['reported_diagnostics']; j=h['judge']; r=h['reserved']
    cards=''.join([metric('Software regression',ratio(k['software_passed'],k['software_cases']),'Owner-reported; software, not AI accuracy'),metric('Final challenge',ratio(f['passed'],f['cases']),'Code-aware, not independent'),metric('Answerable cases',ratio(f['answerable_passed'],f['answerable_cases']),'Three unnecessary restrictions'),metric('Non-answer cases',ratio(f['nonanswer_passed'],f['nonanswer_cases']),'No unexpected answers in this set')])
    rows=d['stages']+[['36E.3B','Reserved reader candidate',r['passed'],r['cases'],'Failed gate: four unexpected answers'],['38B.1','Remediation replay',k['remediation_after'],k['remediation_cases'],'Previously 7/12; owner-reported'],['38B.3','Authorized arithmetic',a['passed'],a['cases'],'Six valid operations and four blocked requests'],['38B.4','Pair routing diagnostics',k['integration_pair_passed'],k['integration_cases_each'],'Owner-reported'],['38B.4','Single lookup diagnostics',k['integration_single_passed'],k['integration_cases_each'],'Owner-reported'],['38B.4','Browser smoke',k['browser_smoke_passed'],k['browser_smoke_cases'],'Owner-assisted UAT'],['38B.5','Final serving challenge',f['passed'],f['cases'],'Three supported requests restricted; no release']]
    bench=t(['Step','Experiment','Passed / total','Meaning'],[[x,y,ratio(p,n),z] for x,y,p,n,z in rows])
    judge_rows=[[g,ratio(v['hybrid']['matches'],v['hybrid']['labeled']),ratio(v['hybrid']['false_passes'],v['hybrid']['label_fail']),hist.pct(v['hybrid']['failure_detection_rate'])] for g,v in j['groups'].items()]
    online_rows=[[mode,v,mx[v]['outputs'],mx[v]['reviews'],ratio(mx[v]['reviewed_pass'],mx[v]['reviews'])] for mode,mx in h['online']['by_mode'].items() for v in ('baseline','candidate')]
    latest_shadow=sum(x['events'] for x in l['single_lookup_shadow']['by_mode'].values())
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>FinLens | Consolidated evaluation</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f3f6f5;color:#142d34;font:15px/1.6 system-ui,sans-serif}}main{{max-width:1180px;margin:auto;padding:36px 22px}}header{{border-bottom:1px solid #c9d7d2;padding-bottom:18px}}h1{{font-size:34px;margin:0}}h2{{font-size:21px;margin:32px 0 9px}}small,.muted,footer{{color:#50696a}}p{{margin:8px 0 14px}}.alert{{border-left:4px solid #a97722;background:white;padding:16px;margin:20px 0}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}}article{{background:white;border:1px solid #d5dfda;border-radius:12px;padding:18px}}article strong{{display:block;font-size:26px;margin:4px 0}}article p{{font-size:13px;margin:0}}.scroll{{overflow:auto;border:1px solid #d5dfda;border-radius:9px;background:white}}table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{padding:10px 12px;text-align:left;border-bottom:1px solid #e3ebe7;vertical-align:top}}th{{background:#e5efeb}}footer{{border-top:1px solid #c9d7d2;margin-top:28px;padding-top:16px;font-size:13px}}@media print{{main{{padding:0}}article,tr{{break-inside:avoid}}}}
</style></head><body><main><header><small>FINLENS / EVALUATION &amp; RELEASE REVIEW</small><h1>Consolidated evaluation</h1><p class="muted">Aggregate snapshot · {e(d['generated_at'])}</p></header><div class="alert"><b>Bounded local demonstration only.</b> Production release blocked. The reader candidate and experimental judge are not authorized. Final challenge gate did not pass.</div><div class="cards">{cards}</div><h2>01 / Experiment history</h2><p>Different datasets, stages and denominators; do not aggregate or compare these as one accuracy score. No independent gold labels.</p>{bench}<h2>02 / Final challenge</h2><p>First run: {e(RUN)}. Failed IDs: {e(', '.join(map(str,f['failed_tests'])))}. Supported question formulations rejected by the bounded planner. No unexpected answers: {f['unexpected_answers']}/{f['nonanswer_cases']} negative cases. Scope: {h['approved_records']} retrieval-approved records and {a['authorized_pairs']} separately authorized local pairs.</p><h2>03 / Local usage</h2><p>Latest research application: {l['turns']} turns. Activity counts are not scored accuracy. Single-lookup shadow events: {latest_shadow}; no reviews means accuracy unavailable.</p>{t(['Route','Turns'],sorted(l['routes'].items()))}{t(['Status','Turns'],sorted(l['statuses'].items()))}<h2>04 / Historical shadow evaluation</h2><p>Owner labels, not independent gold. Historical logs are separate from current application logs.</p>{t(['Traffic','Variant','Outputs','Reviewed','Reviewed pass rate'],online_rows)}<h2>05 / Frozen LLM-as-judge experiment</h2><p>{j['model_calls']} model calls. All seven labeled failures across the reference groups were accepted in the frozen experiment; groups may overlap. Agreement alone is misleading. Do not use the judge for automatic approval.</p>{t(['Reference group','Agreement','False passes','Failure detection'],judge_rows)}<h2>06 / Readiness</h2><p>Owner-reported browser checks: {k['browser_checks_confirmed']}/{k['browser_checks_total']} confirmed. Local demo only. Before public release: independent semantic labels, broader validated query coverage, expanded evidence permissions, secure storage/authentication and monitoring. No live market data or investment advice.</p><footer>{e(k['source'])} Historical counts read from existing local summaries; the original reserved/judge lineage and selected final run are checked. No model calls, raw questions, financial values, evidence passages or event IDs exported. Rebuild to refresh activity; prior snapshots retained.</footer></main></body></html>'''

def run(root):
    d=collect(root);target=root/OUT/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');target.mkdir(parents=True,exist_ok=False,mode=0o700)
    (target/'index.html').write_text(render(d),encoding='utf-8');(target/'summary.json').write_text(json.dumps(d,indent=2,allow_nan=False),encoding='utf-8')
    return {'dashboard':str(target/'index.html'),'summary':str(target/'summary.json'),'model_calls':0,'production_validated':False,'raw_content_in_report':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--local-use-confirmed',action='store_true');args=parser.parse_args()
    if not args.local_use_confirmed:parser.error('Confirm local owner use.')
    os.umask(0o077);sys.addaudithook(m.shadow.ret.emb.block_network)
    try:print(json.dumps(run(Path.cwd().resolve()),indent=2))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError,m.shadow.sqlite3.Error) as exc:parser.exit(1,f'STOP: {exc}\n')
if __name__=='__main__':main()
