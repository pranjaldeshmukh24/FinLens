"""Validate frozen development labels against the local verified fact snapshot; no retrieval or API."""
import json
from decimal import Decimal, ROUND_HALF_UP
from chunk_verified_facts import ROOT, INPUT, load_facts, digest

def main():
    d=json.loads((ROOT/'datasets/private/gold_pilot_v1.json').read_text()); facts=load_facts(INPUT)
    if digest(facts)!=d['facts_sha256']: raise ValueError('Dataset changed; review gold labels before use')
    index={f['fact_id']:f for f in facts}; seen=set()
    for c in d['cases']:
        if c['id'] in seen: raise ValueError('Duplicate case ID')
        seen.add(c['id']); e=c['expected']; fs=[index[x['fact_id']] for x in e['evidence']]
        for f,r in zip(fs,e['evidence']):
            if any(f[k]!=v for k,v in r.items()): raise ValueError('Evidence mismatch')
        if e['status']=='answered': assert Decimal(e['value'])==Decimal(fs[0]['value'])
        elif e['status']=='calculated':
            a,b=[Decimal(f['value']) for f in fs]; op=c['request']['operation']; v=a-b if op=='difference' else (a/b if op=='ratio' else (a-b)/b)*100
            assert v.quantize(Decimal('.01'),rounding=ROUND_HALF_UP)==Decimal(e['value'])
        else: assert not fs and e['value'] is None
    print(f"Validated {len(seen)} development labels | {len(facts)} source facts | no retrieval, LLM or API calls")
if __name__=='__main__': main()
