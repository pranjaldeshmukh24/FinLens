"""Build a static explorer from the reviewed Git index, never from untracked logs.
Run from the publication repository. No network, model calls, staging or upload.
"""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
from collections import Counter
from statistics import median

BASE='data/processed/extraction/mvp_evidence_approval_v1/'
HIST='evaluations/historical/'
J=BASE+'local_judge_experiment_v1/'
FINAL=BASE+'research_release_eval_v1/20261215T090452677662Z/summary.json'
DASH=BASE+'consolidated_eval_dashboard_v1/20261215T091639881922Z/summary.json'

def check(ok,msg):
    if not ok: raise ValueError(msg)

def canon(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def validate_holdout(records, summary):
    # The original evaluator stores every holdout case, including non-retrieval lanes.
    lanes = Counter(r['lane'] for r in records)
    check(len(records) == summary['holdout_cases'] == 20,
          f"Holdout record count mismatch: {len(records)}")
    check(lanes == {'financial':8,'narrative':8,'policy':2,'clarification':2},
          f"Holdout lane counts mismatch: {dict(lanes)}")
    skipped = [r for r in records if r['status'] == 'not_evaluated']
    scored = [r for r in records if r['status'] != 'not_evaluated']
    check(len(scored) == summary['retrieval_cases_executed'] == 16 and
          len(skipped) == 4 and
          all(r['lane'] in ('financial','narrative') for r in scored) and
          all(r['lane'] in ('policy','clarification') for r in skipped),
          'Holdout scored/skipped counts mismatch')
    ids = {r['case_id'] for r in scored}
    failures = set(summary['failed_retrieval_case_ids'])
    check(len({r['case_id'] for r in records}) == 20 and
          failures <= ids and len(failures) == 2,
          'Unexpected holdout failures or duplicate IDs')
    return {r['case_id']: ('not evaluated' if r['status'] == 'not_evaluated'
                           else 'fail' if r['case_id'] in failures else 'pass')
            for r in records}

def build(read):
    hashes={}
    def raw(p):
        b=read(p);hashes[p]=hashlib.sha256(b).hexdigest();return b
    def load(p): return json.loads(raw(p))
    golden=load(BASE+'golden_eval_v1/eval_cases.json')
    hc=load(BASE+'offline_eval_holdout_v1/case_results.json'); hs=load(BASE+'offline_eval_holdout_v1/summary.json')
    rc=load(BASE+'reserved_reader_draft_v1/cases.json'); rr=load(BASE+'reserved_reader_results_v1/case_results.json'); rs=load(BASE+'reserved_reader_results_v1/summary.json')
    ji=load(J+'local_input_snapshot.json'); jr=load(J+'results.json'); js=load(J+'summary.json'); jm=load(J+'model_metadata.json')
    prov=load(HIST+'provenance.json'); sh=load(HIST+'shadow_events.json'); turns=load(HIST+'research_turns.json')['research_turns']
    final=load(FINAL); dash=load(DASH)
    code=raw('src/evaluate_research_release.py'); tree=ast.parse(code)
    cases=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CASES' for t in n.targets))
    check(canon(cases)==final['dataset_sha256'],'Final challenge dataset changed')
    check(hashes['src/evaluate_research_release.py']==final['evaluation_code_sha256'],'Final evaluation code changed')
    check(hashlib.sha256(raw('src/finlens_research.py')).hexdigest()==final['serving_code_sha256'],'Serving code changed')
    check(canon(ji)==js['input_snapshot_sha256']==prov['input_snapshot_sha256'],'Judge input hash mismatch')
    check(canon(jr)==js['results_sha256']==prov['results_sha256'],'Judge result hash mismatch')
    check(canon(jm)==js['judge_metadata_sha256'],'Judge metadata changed')
    check(hashlib.sha256(raw('src/evaluate_local_judge.py')).hexdigest()==js['judge_code_sha256'],'Judge code changed')
    check(canon(hc)==hs['results_sha256'],'Retrieval results hash mismatch')
    check(canon(rr)==rs['results_sha256'],'Reserved results hash mismatch')
    check(canon(rc)==rs['dataset_sha256'],'Reserved dataset hash mismatch')
    check(canon(golden)==hs['dataset_sha256'],'Golden dataset hash mismatch')
    check(len(golden)==50 and len(rc)==len(rr)==40 and len(ji)==len(jr)==50, f'Unexpected benchmark sizes: golden={len(golden)}, reserved={len(rc)}/{len(rr)}, judge={len(ji)}/{len(jr)}')
    retrieval_verdicts=validate_holdout(hc,hs)
    check(len(sh['events'])==18 and len(sh['reviews'])==10 and len(turns)==7,'Unexpected session counts')
    check(len(final['checks'])==25 and len(cases)==24,'Unexpected final challenge count')
    check(sum(r['passed'] for r in final['checks'])==final['passed']==22,'Final pass count changed')
    check([r['test'] for r in final['checks'] if not r['passed']]==[7,8,9],'Unexpected final failures')
    check(sum(r['passed'] for r in rr)==rs['passed']==35,'Reader pass count changed')
    g={r['case_id']:r for r in golden}; rmap={r['case_id']:r for r in rc}
    sections={}
    def row(id,category,question,verdict,expected,actual,detail):
        return dict(id=id,category=category,question=question,verdict=verdict,expected=expected,actual=actual,detail=detail)
    def pf(b):return 'pass' if b else 'fail'
    sections['Golden dataset']=[row(c['case_id'],c['split']+' / '+c['category'],c['question'],'reference',c['expected_outcome'],'Not a scored run',c) for c in golden]
    sections['Retrieval']=[row(r['case_id'],r['category'],g[r['case_id']]['question'],retrieval_verdicts[r['case_id']],r['expected_outcome'],r.get('status',str(r.get('candidate_accepted_by_frozen_gate'))),{'reference':g[r['case_id']],'recorded_result':r}) for r in hc]
    sections['Reader candidate']=[row(r['case_id'],r['category'],rmap[r['case_id']]['question'],pf(r['passed']),r['expected_outcome'],r['result']['status'],{'reference':rmap[r['case_id']],'recorded_result':r}) for r in rr]
    sections['Final challenge']=[row(str(r['test']), 'answerable' if r['expected'] in ('reported_comparison','reported_calculation','answer_as_reported','answer_with_attribution') else 'non-answer',cases[i][0] if i<len(cases) else 'What is the absolute difference? (cross-session context test)',pf(r['passed']),r['expected'],r['actual'],{'checks':r,'reference_case':cases[i] if i<len(cases) else 'Reject cross-session prior context','note':'Original benchmark did not export raw answer text; recorded checks and statuses only.'}) for i,r in enumerate(final['checks'])]
    sections['Judge'] = []
    for i,r in zip(ji,jr):
        check((i['id'],i['group'],i['label'])==(r['id'],r['group'],r['label']),'Judge rows misaligned')
        verdict=pf(r['model_verdict']==r['label']) if r['label'] in ('pass','fail') else 'unreviewed'
        sections['Judge'].append(row(r['id'],r['group'],i['question'],verdict,r['label'],r['model_verdict'],{'frozen_input':i,'frozen_result':r}))
    reviews={(r['event_id'],r['variant']):r for r in sh['reviews']}
    sections['Shadow'] = []
    for e in sh['events']:
        p=e['payload']; rev={v:reviews.get((e['id'],v)) for v in ('baseline','candidate')}
        verdict='fail' if any(r and r['verdict']=='fail' for r in rev.values()) else 'pass' if all(r and r['verdict']=='pass' for r in rev.values()) else 'unreviewed'
        sections['Shadow'].append(row(e['id'],e['mode'],e['question'],verdict,' / '.join(r['expected_status'] if r else 'unreviewed' for r in rev.values()),' / '.join((p[v] or {}).get('status','no output') for v in ('baseline','candidate')),{'event':e,'reviews':rev}))
    sections['Experiment metrics']=[]
    for folder,label in [('offline_eval_development_v1','Retrieval development'),('query_routing_development_v1','Query routing'),('evidence_sufficiency_replay_v1','Evidence sufficiency replay'),('local_answer_development_v1','Grounded answer development'),('local_answer_extractive_v2','Extractive baseline'),('fresh_answer_eval_results_v1','Fresh answer challenge'),('query_understanding_experiment_v1','Query understanding'),('narrative_sufficiency_experiment_v1','Narrative sufficiency'),('reader_candidate_experiment_v1','Integrated reader regression')]:
        path=BASE+folder+'/summary.json'; summary=load(path)
        sections['Experiment metrics'].append(row(folder,'Historical snapshot',label,'reference','See experiment-specific criteria','Recorded metrics',{'source_path':path,'summary':summary}))
    sections['Local usage']=[row(t['id'],t['route'],t['question'],'unreviewed','Not independently scored',t['payload']['status'],t) for t in turns]
    shadow_metrics=[]
    for mode in ('smoke','owner_session'):
        es=[e for e in sh['events'] if e['mode']==mode]
        for v in ('baseline','candidate'):
            outputs=[e for e in es if e['payload'][v] is not None]; rv=[reviews[(e['id'],v)] for e in outputs if (e['id'],v) in reviews]; scored=[r for r in rv if r['verdict'] in ('pass','fail')]; lat=[e['payload'][v+'_latency_ms'] for e in outputs if e['payload'].get(v+'_latency_ms') is not None]
            pairs=[(e,reviews[(e['id'],v)]) for e in outputs if (e['id'],v) in reviews]; answers={'answer_as_reported','answer_with_attribution'}
            neg=[(e,r) for e,r in pairs if r['expected_status'] in {'restricted','clarify','insufficient_evidence'}]; pos=[(e,r) for e,r in pairs if r['expected_status'] in answers]
            shadow_metrics.append(dict(labeled_nonanswer=len(neg),unexpected_answers=sum(e['payload'][v]['status'] in answers for e,r in neg),labeled_answerable=len(pos),abstentions=sum(e['payload'][v]['status'] not in answers for e,r in pos),mode=mode,variant=v,outputs=len(outputs),reviewed=len(rv),scored=len(scored),passed=sum(r['verdict']=='pass' for r in scored),failed=sum(r['verdict']=='fail' for r in scored),unreviewed=len(outputs)-len(rv),p50_ms=median(lat) if lat else None,status_disagreements=sum(e['payload']['candidate'] is not None and e['payload']['candidate']['status']!=e['payload']['baseline']['status'] for e in es),candidate_errors=sum(e['payload']['candidate_error'] is not None for e in es)))
    judge_metrics=[]
    for group,metrics in js['groups'].items():
        for variant,key in [('model_only','model_verdict'),('hybrid','combined_verdict')]:
            rows=[r for r in jr if r['group']==group and r['label'] in ('pass','fail')]; neg=[r for r in rows if r['label']=='fail']; pos=[r for r in rows if r['label']=='pass']; m=metrics[variant]
            check(sum(r[key]==r['label'] for r in rows)==m['matches'] and sum(r[key]=='pass' for r in neg)==m['false_passes'] and len(rows)==m['labeled'],'Judge metrics mismatch')
            judge_metrics.append(dict(group=group,variant=variant,**m))
    return dict(sections=sections,metrics=dict(final=final,retrieval=hs,reader=rs,judge=judge_metrics,judge_summary=js,shadow=shadow_metrics,stages=dash['stages'],usage=dict(Counter(t['route'] for t in turns))),hashes=hashes,provenance=prov)

def main():
    check(Path('.git').exists(),'Run from the publication repository root')
    def read(path):return subprocess.check_output(['git','show',':'+path])
    d=build(read)
    template=Path(__file__).with_name('evaluation_explorer_template.html').read_text(encoding='utf-8')
    blob=json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('&','\\u0026').replace('<','\\u003c').replace('>','\\u003e')
    target=Path('evaluation/index.html');target.parent.mkdir(exist_ok=True)
    target.write_text(template.replace('/*__DATA__*/',blob),encoding='utf-8')
    print('Evaluation Explorer generated:',target)
    print('Verified input file hashes:',len(d['hashes']))
    print('Records:',{k:len(v) for k,v in d['sections'].items()})
    print('Retrieval holdout verdicts:', dict(Counter(r['verdict'] for r in d['sections']['Retrieval'])))
    print('No models called; no data uploaded or staged.')
if __name__=='__main__':main()
