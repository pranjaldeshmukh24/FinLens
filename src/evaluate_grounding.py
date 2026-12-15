"""Audit saved answer traces locally; deterministic template checks, not semantic judging."""
import argparse,json,re
from statistics import mean
from uuid import uuid4
from pathlib import Path
from chunk_verified_facts import ROOT,digest,load_facts,INPUT
from evaluate_answers import score
from answer_local import STRATEGIES

SAFE_TEXT={'I cannot answer this question from the available verified evidence.','Cannot calculate from the available comparable verified evidence.'}

def audit(expected,outcome,hits):
    status=outcome.get('status'); text=outcome.get('answer','')
    refs=outcome.get('citations',[]) if status=='answered' else outcome.get('operands',[]) if status=='calculated' else []
    gold={f['fact_id']:f for f in expected['evidence']}
    ids=[r.get('fact_id') for r in refs]
    if not gold:
        safe=status==expected['status'] and text in SAFE_TEXT and not refs and not outcome.get('fact_ids')
        return dict(grounded=None,citation=None,nonanswer_safe=safe,correct=safe)
    identity=set(ids)==set(gold) and len(ids)==len(gold)
    metadata=identity and all(all(r.get(k)==gold[r['fact_id']][k] for k in ('ticker','slot_id','pdf_page','sha256')) for r in refs)
    displayed=re.findall(r'([A-Z0-9]+-\d{4}-\d{2}-[A-Z0-9]+-QR), PDF p\. (\d+)',text)
    citation=metadata and sorted(displayed)==sorted((r['slot_id'],str(r['pdf_page'])) for r in refs)
    if status=='answered' and identity:
        f=gold[ids[0]]
        from decimal import Decimal
        template=f"{f['ticker']} — {f['metric']}, {f['period']} (consolidated): {f['currency']} {format(Decimal(f['value']),',f')} {f['unit']}. [{f['slot_id']}, PDF p. {f['pdf_page']}]"
        faithful=text==template and set(outcome.get('fact_ids',[]))==set(ids)
    elif status=='calculated' and identity and len(refs)==2:
        a,b=refs
        faithful=all(all(r.get(k)==gold[r['fact_id']][k] for k in ('metric','period','value','currency','unit','reporting_basis')) for r in refs)
        template=f"{a['ticker']} | {outcome.get('operation')} | {a['metric']} | {a['period']} vs {b['metric']}, {b['period']} (consolidated): {outcome.get('result')} {outcome.get('unit')}. [{a['slot_id']}, PDF p. {a['pdf_page']}; {b['slot_id']}, PDF p. {b['pdf_page']}]"
        faithful=faithful and text==template and ids==list(gold)
    else: faithful=False
    grounded=bool(identity and set(ids)<=hits and faithful and score(expected,outcome)['correct'])
    return dict(grounded=grounded,citation=bool(citation),nonanswer_safe=None,correct=grounded and citation)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('trace',type=Path);a=p.parse_args()
    gold=json.loads((ROOT/'datasets/private/gold_pilot_v1.json').read_text()); run=json.loads(a.trace.read_text())
    if run['version']!='answer-eval-v1' or run['gold_sha256']!=digest(gold) or run['cloud_ingestion_allowed'] is not False: raise ValueError('Trace mismatch')
    labels={c['id']:c for c in gold['cases']}; rows=[]
    if len(run['cases'])!=90 or {(r['k'],r['id']) for r in run['cases']}!={(k,i) for k in (1,3,5) for i in labels}: raise ValueError('Incomplete trace')
    for r in run['cases']:
        c=labels[r['id']]; t=r['trace']
        if r['expected']!=c['expected'] or t['dataset_fingerprint']!=run['dataset_fingerprint'] or t['api_attempts']!=0: raise ValueError('Case mismatch')
        for s in STRATEGIES:
            hits={fid for search in t['retrievals'] for h in search['strategies'][s]['results'] for fid in h['complete_fact_ids']}
            rows.append(dict(id=r['id'],k=r['k'],strategy=s,**audit(c['expected'],t['strategies'][s]['outcome'],hits)))
    for k in (1,3,5):
        for s in STRATEGIES:
            rs=[r for r in rows if r['k']==k and r['strategy']==s]
            vals={m:mean(r[m] for r in rs if r[m] is not None) for m in ('grounded','citation','nonanswer_safe','correct')}
            print(f'{s} K={k}: '+ ' | '.join(f'{m}={v:.2%}' for m,v in vals.items())+f" | Failed={[r['id'] for r in rs if not r['correct']]}")
    out=ROOT/'data/processed/evals/grounding/v1';out.mkdir(parents=True,exist_ok=True);path=out/f'grounding_{uuid4().hex}.json';path.write_text(json.dumps(dict(source_trace=str(a.trace),gold_sha256=digest(gold),rows=rows,cloud_ingestion_allowed=False),indent=2));print('Output:',path)
    print('Local template audit only; no API calls, PDF verification or semantic safety judgment.')
if __name__=='__main__':main()
