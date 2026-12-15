"""Local development retrieval evaluation, using frozen gold labels."""
import argparse
import json
from datetime import datetime, timezone
from statistics import mean
from uuid import uuid4
from run_local_pipeline import LocalPipeline, STRATEGIES
from chunk_verified_facts import ROOT, digest


def score(expected, rankings, k):
    """Union complete fact coverage; RR uses earliest rank in any operand search."""
    if not expected or k < 1:
        raise ValueError('Nonempty expected evidence and positive K required')
    ranks = {}
    for hits in rankings:
        for hit in hits[:k]:
            for fid in expected.intersection(hit['complete_fact_ids']):
                ranks[fid] = min(ranks.get(fid, hit['rank']), hit['rank'])
    return {'recall':len(ranks)/len(expected), 'hit':int(bool(ranks)),
            'reciprocal_rank':1/min(ranks.values()) if ranks else 0.0,
            'all_evidence':int(len(ranks)==len(expected)),
            'missing_fact_ids':sorted(expected-ranks.keys()), 'fact_ranks':ranks}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--top-k',type=int,default=5)
    p.add_argument('--unfiltered',action='store_true')
    a=p.parse_args()
    if a.top_k<1: p.error('Positive top-k required')
    gold=json.loads((ROOT/'datasets/private/gold_pilot_v1.json').read_text())
    pipeline=LocalPipeline.load()
    if digest(pipeline.facts)!=gold['facts_sha256'] or gold['cloud_ingestion_allowed'] is not False:
        raise ValueError('Gold snapshot or rights mismatch')
    if any(c['split']!='development' for c in gold['cases']): raise ValueError('Development only')
    ks=sorted({1,min(3,a.top_k),a.top_k}); rows=[]
    for c in gold['cases']:
        expected={e['fact_id'] for e in c['expected']['evidence']}
        if not expected: continue
        trace=pipeline.run(**c['request'],top_k=a.top_k,unfiltered=a.unfiltered)
        row={'id':c['id'],'category':c['category'],'expected_fact_ids':sorted(expected),'trace':trace,'scores':{}}
        for s in STRATEGIES:
            rankings=[r['strategies'][s]['results'] for r in trace['retrievals']]
            row['scores'][s]={str(k):score(expected,rankings,k) for k in ks}
        rows.append(row)
    if not rows: raise ValueError('No eligible cases')
    summary={}
    for s in STRATEGIES:
        summary[s]={}
        for k in ks:
            vals=[r['scores'][s][str(k)] for r in rows]
            summary[s][str(k)]={m:mean(v[m] for v in vals) for m in ('recall','hit','reciprocal_rank','all_evidence')}
            v=summary[s][str(k)]
            print(f"{s} K={k}: Recall={v['recall']:.2%} | Hit={v['hit']:.2%} | MRR={v['reciprocal_rank']:.4f} | All evidence={v['all_evidence']:.2%}")
    out=ROOT/'data/processed/evals/retrieval/v1'; out.mkdir(parents=True,exist_ok=True)
    path=out/f'retrieval_{uuid4().hex}.json'
    path.write_text(json.dumps({'version':'retrieval-eval-v1','created_at':datetime.now(timezone.utc).isoformat(),'gold_sha256':digest(gold),'dataset_fingerprint':pipeline.fingerprint,'top_k_per_search':a.top_k,'unfiltered':a.unfiltered,'eligible':len(rows),'excluded_no_gold_evidence':len(gold['cases'])-len(rows),'summary':summary,'cases':rows,'rights_status':'pending_review','cloud_ingestion_allowed':False},indent=2,allow_nan=False)+'\n')
    print(f'Evaluated {len(rows)} evidence-bearing cases; excluded {len(gold["cases"])-len(rows)} no-evidence cases.')
    print('Output:',path); print('Local development only. No LLM or API calls. Multi-search scores use union coverage and best rank, not a single ranked list.')

if __name__=='__main__': main()
