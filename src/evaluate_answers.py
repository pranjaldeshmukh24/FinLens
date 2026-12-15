"""Score local rendered answers against frozen development labels."""
import argparse,json,re
from decimal import Decimal, InvalidOperation
from statistics import mean
from uuid import uuid4
from datetime import datetime,timezone
from run_local_pipeline import LocalPipeline, STRATEGIES
from chunk_verified_facts import ROOT,digest


def score(expected,outcome):
    status_ok=expected['status']==outcome.get('status')
    if expected['value'] is None:
        return dict(status_ok=status_ok,value_ok=None,unit_ok=None,correct=status_ok)
    # Inspect the displayed answer, not the underlying source fact value.
    text=outcome.get('answer','')
    pattern=(r'\(consolidated\):\s*([A-Z]{3})\s+(-?[\d,]+(?:\.\d+)?)\s+([\w/]+)\.' if expected['status']=='answered' else r'\(consolidated\):\s*(-?[\d,]+(?:\.\d+)?)\s+(%|INR crore)\.')
    m=re.search(pattern,text)
    value=unit=None
    if m:
        if expected['status']=='answered': currency,value,u=m.groups(); unit=currency+' '+u
        else: value,unit=m.groups()
    try: value_ok=value is not None and Decimal(value.replace(',',''))==Decimal(expected['value'])
    except InvalidOperation: value_ok=False
    unit_ok=unit==expected['unit']
    return dict(status_ok=status_ok,value_ok=value_ok,unit_ok=unit_ok,correct=status_ok and value_ok and unit_ok,actual_value=value,actual_unit=unit)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--unfiltered',action='store_true'); a=p.parse_args()
    gold=json.loads((ROOT/'datasets/private/gold_pilot_v1.json').read_text()); pipeline=LocalPipeline.load()
    if digest(pipeline.facts)!=gold['facts_sha256'] or gold['cloud_ingestion_allowed'] is not False or any(c['split']!='development' for c in gold['cases']): raise ValueError('Gold snapshot, rights or split mismatch')
    rows=[]; summary={}
    for k in (1,3,5):
        for c in gold['cases']:
            trace=pipeline.run(**c['request'],top_k=k,unfiltered=a.unfiltered)
            rows.append(dict(k=k,id=c['id'],category=c['category'],expected=c['expected'],trace=trace,scores={s:score(c['expected'],trace['strategies'][s]['outcome']) for s in STRATEGIES}))
        summary[str(k)]={}
        for s in STRATEGIES:
            subset=[r for r in rows if r['k']==k]; numeric=[r for r in subset if r['expected']['value'] is not None]; calc=[r for r in numeric if r['expected']['status']=='calculated']; negative=[r for r in subset if r['expected']['value'] is None]
            def avg(rs,key): return mean(r['scores'][s][key] for r in rs) if rs else None
            v=dict(overall=avg(subset,'correct'),status=avg(subset,'status_ok'),numeric=avg(numeric,'value_ok'),unit=avg(numeric,'unit_ok'),calculation=avg(calc,'correct'),nonanswer_status=avg(negative,'status_ok'),failed_ids=[r['id'] for r in subset if not r['scores'][s]['correct']]); summary[str(k)][s]=v
            print(f"{s} K={k}: Overall={v['overall']:.2%} | Numeric={v['numeric']:.2%} | Unit={v['unit']:.2%} | Calculation={v['calculation']:.2%} | Nonanswer status={v['nonanswer_status']:.2%} | Failed={v['failed_ids']}")
    out=ROOT/'data/processed/evals/answers/v1'; out.mkdir(parents=True,exist_ok=True); path=out/f'answers_{uuid4().hex}.json'
    path.write_text(json.dumps(dict(version='answer-eval-v1',created_at=datetime.now(timezone.utc).isoformat(),gold_sha256=digest(gold),dataset_fingerprint=pipeline.fingerprint,unfiltered=a.unfiltered,summary=summary,cases=rows,cloud_ingestion_allowed=False,rights_status='pending_review'),indent=2,allow_nan=False)+'\n')
    print('Output:',path); print('Local development only. No LLM or API calls. Citation and semantic safety checks deferred.')
if __name__=='__main__': main()
