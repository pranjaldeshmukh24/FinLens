"""Run a local judge against the current app on the benchmark and measure agreement with the automated proxy."""
from pathlib import Path
from collections import Counter
import json, models, argparse,subprocess,time
ROOT=Path(__file__).resolve().parent
def measure(rows):
    c=Counter()
    for t in rows:
        c['evaluated']+=1
        c['matches']+=int(t['verdict']==t['proxy'])
        c['referenceFailures']+=int(t['proxy']=='fail')
        c['detectedFailures']+=int(t['verdict']==t['proxy']=='fail')
        c['falsePasses']+=int(t['verdict']=='pass' and t['proxy']=='fail')
        c['uncertain']+=int(t['verdict']=='uncertain')
        c['errors']+=int('error' in t)
    return dict(c,proxyAgreement=c['matches']/c['evaluated'] if c['evaluated'] else None,
            failureRecall=c['detectedFailures']/c['referenceFailures'] if c['referenceFailures'] else None,
            independentHumanLabels=0,judgeValidated=False)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--limit',type=int,default=230,choices=range(1,231),metavar='1-230')
    ap.add_argument('--output',type=Path,default=Path.home()/'.finlens'/'judge'/time.strftime('%Y%m%d-%H%M%S'))
    ap.add_argument('--inputs-only',action='store_true',help='Check model input construction without inference or output files')
    args=ap.parse_args()
    config=models.configuration()
    if not args.inputs_only and not config['judge']:raise SystemExit('Select an installed model using FINLENS_JUDGE. '+config['reason'])
    lines=subprocess.check_output(['node','benchmark/to_judge.mjs'],cwd=ROOT,text=True).splitlines()
    items=[json.loads(i) for i in lines]
    if len(items)!=230:raise ValueError('Expected 230 benchmark records')
    if args.inputs_only:
        print('Prepared',len(items),'cases,',sum(x['proxy']=='fail' for x in items),'proxy failures. No model calls.')
        return
    args.output.mkdir(parents=True,exist_ok=False,mode=0o700)
    rows=[]
    with (args.output/'verdicts.jsonl').open('x') as out:
        for t in items[:args.limit]:
            start=time.perf_counter()
            try:
                judgment=models.run_model(dict(action='judge',question=t['question'],result=t['result']))
            except (models.ModelError,ValueError) as e:
                judgment=dict(verdict='uncertain',error=type(e).__name__)
            row=dict(judgment,id=t['id'],proxy=t['proxy'],elapsedMs=round(1000*(time.perf_counter()-start)))
            rows.append(row)
            print(json.dumps(row),file=out,flush=True)
            print(len(rows),t['id'],row['verdict'],flush=True)
    result=dict(corpus=items[0]['corpus'],model=config['judge'],prompt=models.JUDGE_VERSION,
                main=measure([x for x in rows if x['id'].startswith('G')]),
                safety=measure([x for x in rows if x['id'].startswith('S')]))
    summary=json.dumps(result,indent=2)
    (args.output/'summary.json').write_text(summary)
    print(summary,args.output)
if __name__=='__main__':main()
