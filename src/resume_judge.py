"""Resume synthetic v1 calibration without repeating valid cases."""
import argparse, json, os, time
from pathlib import Path
from datetime import datetime, timezone
from calibrate_judge import ROWS,E,DIMS,MODEL,SYSTEM,parse,summarize

def expected(i):
    q,a,r=ROWS[i-1]
    return dict(id=f'J-{i:02}',question=q,evidence=E,answer=a,reference=dict(zip(DIMS,r)))

def load(path):
    obj=json.loads(Path(path).read_text())
    if (obj['model'],obj['rubric_version'],obj['system_prompt'])!=(MODEL,'v1',SYSTEM): raise ValueError('Incompatible run')
    valid={}
    for r in obj['cases']:
        i=int(r['id'].split('-')[1]); e=expected(i)
        if any(r[k]!=v for k,v in e.items()): raise ValueError('Case mismatch')
        if r.get('scores') is not None:
            parse(json.dumps(r['scores']))
            if i in valid: raise ValueError('Duplicate case')
            valid[i]=r
    return valid

def report(valid):
    rows=list(valid.values()); s=summarize(rows)
    s['coverage']=f'{len(rows)}/{len(ROWS)}'
    s['pending']=[expected(i)['id'] for i in range(1,len(ROWS)+1) if i not in valid]
    s['disagreements']=[dict(id=r['id'],dimension=d,expected=r['reference'][d],actual=r['scores'][d],reason=r['scores']['reason']) for r in rows for d in DIMS if r['reference'][d]!=r['scores'][d]]
    return s

def main():
    p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('--live',action='store_true'); p.add_argument('--limit',type=int,default=4,choices=range(1,21)); a=p.parse_args()
    valid=load(a.source); pending=[i for i in range(1,len(ROWS)+1) if i not in valid]; print(json.dumps(report(valid),indent=2))
    if not a.live or not pending: return
    from dotenv import load_dotenv
    from groq import Groq
    load_dotenv()
    if os.getenv('GROQ_JUDGE_MODEL')!=MODEL: raise ValueError('Unexpected judge model')
    client=Groq(api_key=os.environ['GROQ_API_KEY'],max_retries=0,timeout=60)
    out=Path(a.source).parent/('resume_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    attempts=[]
    def save():
        tmp=out.with_suffix('.tmp'); tmp.write_text(json.dumps(dict(model=MODEL,rubric_version='v1',system_prompt=SYSTEM,source=a.source,cases=list(valid.values()),new_attempts=attempts,summary=report(valid)),indent=2)); tmp.replace(out)
    save()
    for i in pending[:a.limit]:
        r=expected(i); start=time.monotonic()
        try:
            res=client.chat.completions.create(model=MODEL,messages=[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps({k:r[k] for k in ('question','evidence','answer')})}],temperature=0,max_completion_tokens=2048,response_format={'type':'json_object'})
            r['usage']=res.usage.model_dump() if res.usage else None; r['scores']=parse(res.choices[0].message.content)
        except Exception as exc: r['error']=type(exc).__name__
        r['seconds']=round(time.monotonic()-start,3); attempts.append(r)
        if 'scores' in r: valid[i]=r
        save(); print(r['id'],r.get('error',r.get('scores')))
        if 'error' in r: break
    print(json.dumps(report(valid),indent=2)); print('Output:',out)
if __name__=='__main__': main()
