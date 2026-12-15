"""Step 37C: local aggregate evaluation dashboard; no model inference or serving changes."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from html import escape
import json
import os
from pathlib import Path
import sys
import tempfile
try:
    from . import evaluate_local_judge as judge
except ImportError:
    import evaluate_local_judge as judge

shadow, prep, fresh, reserved = judge.shadow, judge.prep, judge.fresh, judge.reserved
OUT = prep.OUTPUT / 'eval_dashboard_v1'
FROZEN = {'results.json':'f344efdd55d1efda53e2ead4b39990df16e88005de548ffb90654ce38bbba9a4',
          'local_input_snapshot.json':'8f4e26cde47098dc2c002dd2f00a60fd8c01920a31c8c7c95531654e844e422a',
          'model_metadata.json':'55c1d57a305b4496bed54dd5e74cc2380e0e1c81f8ac566090ef7627451465f9'}
CODE = '45ed3a27075f0c6d99ef2d4cf9f56deaaf78bb21cd39e99cbb3dc0c716849c2b'


def verify_judge(root):
    p = root / judge.OUT
    data = {n: prep.read_json(p/n) for n in FROZEN}
    for n, digest in FROZEN.items():
        prep.require(prep.canonical_hash(data[n]) == digest, 'Judge snapshot changed: '+n)
    prep.require(prep.file_hash(Path(judge.__file__)) == CODE, 'Judge code changed.')
    rows, items = data['results.json'], data['local_input_snapshot.json']
    prep.require(len(rows)==len(items)==50 and all((r['id'],r['group'],r['label'],r['expected'],r['actual_status']) == (i['id'],i['group'],i['label'],i['expected'],i['result']['status']) for r,i in zip(rows,items)), 'Judge inputs/results misaligned.')
    s = judge.summarize(rows)
    s.update(judge_metadata_sha256=FROZEN['model_metadata.json'],input_snapshot_sha256=FROZEN['local_input_snapshot.json'],results_sha256=FROZEN['results.json'],judge_code_sha256=CODE)
    prep.require(s==prep.read_json(p/'summary.json'), 'Judge summary inconsistent.')
    return s


def collect(root):
    chunks,vectors,_,path = shadow.verify(root)
    with closing(shadow.ret.read_db(path)) as db: shadow.ret.verify_db(db,chunks,vectors)
    s = verify_judge(root)
    with closing(shadow.connect(root/shadow.DB)) as db:
        db.execute('BEGIN')
        online=shadow.report(db)
        changed=prep.canonical_hash(judge.collect(root,db)) != FROZEN['local_input_snapshot.json']
    r=prep.read_json(root/reserved.OUT/'summary.json')
    # Select only aggregate fields; never export event IDs, questions, answers or evidence.
    offline={k:r[k] for k in ('cases','passed','answerable_cases','answerable_passed','nonanswer_cases','nonanswer_passed','unexpected_answers','answerable_abstentions','near_miss_cases','near_miss_rejected','automatic_gate_passed','by_category','manual_answer_review_pending')}
    return {'version':'mvp-eval-dashboard-v1','generated_at':datetime.now(timezone.utc).isoformat(),'approved_records':len(chunks),'reserved':offline,'online':online,'judge':s,'online_snapshot_changed_since_judge':changed,'production_validated':False,'candidate_release_authorized':False,'judge_release_authorized':False,'raw_content_in_report':False}


def pct(v): return 'N/A' if v is None else f'{100*v:.1f}%'
def ratio(a,b): return f'{a}/{b} ({pct(a/b)})' if b else 'N/A (0 cases)'
def ms(v): return 'N/A' if v is None else f'{v:.2f} ms'
def table(headers, rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+escape(str(x))+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def metric(label,value,note):
    return '<article><small>'+escape(label)+'</small><strong>'+escape(str(value))+'</strong><p>'+escape(note)+'</p></article>'


def render(d):
    r,o,j=d['reserved'],d['online'],d['judge']; groups=j['groups']; modes=o['by_mode']
    neg=sum(g['hybrid']['label_fail'] for g in groups.values())
    false_pass=sum(g['hybrid']['false_passes'] for g in groups.values())
    total=sum(m[v]['outputs'] for m in modes.values() for v in shadow.VARIANTS); reviewed=sum(m[v]['reviews'] for m in modes.values() for v in shadow.VARIANTS)
    cards=metric('Reserved answer benchmark',ratio(r['passed'],r['cases']),'Candidate; automatic proxy labels')+metric('Reviewed online responses',ratio(reviewed,total),'Owner reviews; smoke and owner session')+metric('Judge false passes',ratio(false_pass,neg),'Descriptive pooled count; overlap possible')+metric('Approved evidence',d['approved_records'],'Local pilot only')
    offline=table(['Category','Passed','Cases','Rate'],[[k,v['passed'],v['cases'],pct(v['passed']/v['cases'])] for k,v in sorted(r['by_category'].items())])
    online=table(['Traffic','Variant','Outputs','Reviewed','Pass rate','Unexpected answers / labeled negatives','Abstentions / labeled positives','Median latency'],[[mode,v,m[v]['outputs'],m[v]['reviews'],pct(m[v]['reviewed_pass_rate']),ratio(m[v]['unexpected_answers'],m[v]['labeled_nonanswer_cases']),ratio(m[v]['answerable_abstentions'],m[v]['labeled_answerable_cases']),ms(m[v]['p50_latency_ms'])] for mode,m in modes.items() for v in shadow.VARIANTS])
    execution=table(['Traffic','Events','Candidate errors','Candidate displayed','Status disagreements'],[[mode,m['events'],m['candidate_errors'],m['candidate_displayed'],m['status_disagreements']] for mode,m in modes.items()])
    judges=table(['Reference group','Evaluator','Agreement','False passes','Failure detection','Uncertain/invalid','False failures'],[[g,k,ratio(v['matches'],v['labeled']),ratio(v['false_passes'],v['label_fail']),pct(v['failure_detection_rate']),v['uncertain_or_invalid_on_labeled'],v['false_fails']] for g,group in groups.items() for k,v in group.items()])
    note='Online reviews/events have changed since the frozen judge run. Judge metrics are historical, not refreshed.' if d['online_snapshot_changed_since_judge'] else 'Current event/review snapshot matches the frozen judge inputs.'
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>FinLens | Evaluation monitor</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f5f8;color:#182638;font:15px/1.6 system-ui,sans-serif}main{max-width:1280px;margin:auto;padding:32px 24px}header{border-bottom:1px solid #cbd5e1;padding-bottom:18px}h1{font-size:30px;margin:0}h2{font-size:20px;margin-top:30px}small,.muted{color:#52657b}p{margin:6px 0 12px}.alert{border-left:4px solid #b42318;background:#fff;padding:14px 18px;margin:20px 0}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px}article{background:white;border:1px solid #d5dce5;border-radius:10px;padding:18px}strong{display:block;font-size:26px;line-height:1.4;margin:5px 0}article p{font-size:13px;color:#52657b;margin:0}.scroll{overflow:auto;background:white;border:1px solid #d5dce5;border-radius:8px}table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:11px 13px;border-bottom:1px solid #e4e9ef;vertical-align:top}th{background:#e8eef5;font-weight:650}tr:last-child td{border-bottom:0}footer{margin-top:30px;border-top:1px solid #cbd5e1;padding-top:16px;font-size:13px;color:#52657b}
</style></head><body><main><header><small>FINLENS / LOCAL OWNER PILOT</small><h1>Evaluation monitor</h1><p class="muted">Aggregate snapshot · '''+escape(d['generated_at'])+'''</p></header><div class="alert"><b>Release blocked.</b> Candidate failed the reserved gate. The experimental judge is not validated. No production deployment or automatic approval is authorized.</div><div class="cards">'''+cards+'''</div><h2>01 / Offline reserved benchmark</h2><p>New questions on the same approved corpus. Automatic checks are not independent semantic labels; manual answer review remains pending.</p><p>Answerable: '''+ratio(r['answerable_passed'],r['answerable_cases'])+''' · Non-answer: '''+ratio(r['nonanswer_passed'],r['nonanswer_cases'])+''' · Unexpected answers: '''+str(r['unexpected_answers'])+''' · Near-miss rejection: '''+ratio(r['near_miss_rejected'],r['near_miss_cases'])+'''</p>'''+offline+'''<h2>02 / Local shadow evaluation</h2><p>Only baseline responses are displayed in owner sessions. Reviews are owner labels, not independent gold. Latency excludes model loading; paths execute sequentially, not a controlled benchmark.</p>'''+execution+online+'''<h2>03 / Frozen judge experiment</h2><p>'''+escape(note)+'''</p><p>Model calls: '''+str(j['model_calls'])+''' · Invalid outputs: '''+str(j['invalid_model_outputs'])+''' · Structural failures: '''+str(j['structural_failures'])+''' · Mean model latency: '''+ms(j['judge_latency_ms_total']/j['model_calls'] if j['model_calls'] else None)+'''</p>'''+judges+'''<p>Always-pass agreement equals the reference pass prevalence. Failure detection and false passes matter more than aggregate agreement. Reference groups can overlap; do not treat them as independent observations. N/A means no eligible denominator.</p><footer>Static local report. No raw questions, answers, evidence passages, event identifiers, external scripts, fonts or telemetry. Rebuild to refresh online counts; judge and reserved results remain frozen. No real-time production traffic.</footer></main></body></html>'''


def run(root):
    d=collect(root); out=root/OUT; out.mkdir(parents=True,exist_ok=True,mode=0o700)
    # New timestamped snapshot; previous reports retained.
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    with tempfile.TemporaryDirectory(prefix='.dashboard-',dir=out) as temp:
        p=Path(temp); (p/'index.html').write_text(render(d),encoding='utf-8'); (p/'summary.json').write_text(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
        target=out/stamp; target.mkdir(mode=0o700)
        for name in ('index.html','summary.json'): (p/name).replace(target/name)
    return {'dashboard':str(target/'index.html'),'summary':str(target/'summary.json'),'candidate_release_authorized':False,'judge_release_authorized':False,'raw_content_in_report':False,'model_calls':0}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--local-use-confirmed',action='store_true'); a=p.parse_args()
    if not a.local_use_confirmed: p.error('Confirm local use.')
    os.umask(0o077); os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1'); sys.addaudithook(shadow.ret.emb.block_network)
    try: print(json.dumps(run(Path.cwd().resolve()),indent=2))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError,shadow.sqlite3.Error) as exc: p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__': main()
