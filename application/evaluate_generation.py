"""Run the actual installed writer on the 230 regression and 20 fresh cases; no network."""
import argparse, hashlib, json, os, subprocess, time
from pathlib import Path
import models

ROOT = Path(__file__).resolve().parent
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--inputs-only', action='store_true')
    ap.add_argument('--output', type=Path, default=Path.home()/'.finlens'/'generation'/time.strftime('%Y%m%d-%H%M%S'))
    args=ap.parse_args()
    config=models.configuration()
    if not args.inputs_only and not config['generator']:
        raise SystemExit('No local writer available. '+config['reason'])
    rows=[json.loads(line) for line in subprocess.check_output(['node','benchmark/model-inputs.mjs'],cwd=ROOT,text=True).splitlines()]
    if len(rows)!=250: raise ValueError('Expected 250 reference cases')
    eligible=lambda r:r['result']['status']=='answer' and r['result'].get('route')=='retrieval'
    if args.inputs_only:
        print(json.dumps(dict(cases=len(rows),eligible=sum(map(eligible,rows)),modelCalls=0)))
        return
    os.umask(0o077)
    args.output.mkdir(parents=True,exist_ok=False,mode=0o700)
    model_calls=0
    with (args.output/'responses.jsonl').open('x') as stream:
        for i,row in enumerate(rows,1):
            start=time.perf_counter()
            row.update(candidate=dict(row['result']),attempted=eligible(row),generated=False)
            if row['attempted']:
                model_calls+=1
                try:
                    output=models.run_model(dict(action='synthesize',question=row['question'],result=row['result']))
                    row['candidate'].update(text=output['text'],model=output['model'],claims=output['claims'])
                    row.update(generated=True,tokens=output['tokens'])
                except (models.ModelError,ValueError) as error:
                    row['error']=str(error)
            row['elapsedMs']=1000*(time.perf_counter()-start)
            print(json.dumps(row),file=stream,flush=True)
            if row['attempted']: print(i,row['test']['id'],'generated' if row['generated'] else 'fallback',flush=True)
    scored=json.loads(subprocess.check_output(['node','benchmark/model-score.mjs'],input='\n'.join(map(json.dumps,rows)),cwd=ROOT,text=True))
    scored.update(model=config['generator'],prompt=models.SYNTHESIS_VERSION,attemptedModelRequests=model_calls,
                  corpus=rows[0]['corpus'],independentHumanLabels=0,semanticFaithfulnessValidated=False,
                  productionValidated=False,localInferenceAPICost=0,hashes={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in
                  ['models.py','core.mjs','numbers.mjs','retrieval.mjs','benchmark/cases.json','benchmark/fresh-cases.json','benchmark/score.mjs','data/chunks.json.gz','data/financial.json','data/lsa.json.gz']})
    (args.output/'model-comparison.json').write_text(json.dumps(scored,indent=2)+'\n')
    print(json.dumps(scored['summary'],indent=2),args.output)
if __name__=='__main__': main()
