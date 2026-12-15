"""Step 27C: deterministic local arithmetic from verified retrieved facts only."""
import argparse
import calendar
import json
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext
from pathlib import Path
from answer_local import ALIASES, REF_KEYS, STRATEGIES, evidence, normalize
from chunk_verified_facts import ROOT, INPUT, load_facts, digest


def period_parts(period):
    kind, sep, iso = period.partition(' ended ')
    if not sep or kind not in ('quarter', 'year'):
        raise ValueError('Use quarter ended YYYY-MM-DD or year ended YYYY-MM-DD')
    d = date.fromisoformat(iso)
    if d.month not in (3,6,9,12) or d.day != calendar.monthrange(d.year,d.month)[1] or (kind=='year' and d.month!=3):
        raise ValueError('Invalid Indian fiscal reporting period')
    return kind,d


def previous_period(period, operation):
    kind,d=period_parts(period)
    if operation=='yoy': y,m=d.year-1,d.month
    elif operation=='qoq' and kind=='quarter':
        y,m=(d.year-1,12) if d.month==3 else (d.year,d.month-3)
    else: raise ValueError('QoQ requires a quarter; unsupported period operation')
    return f'{kind} ended {y:04d}-{m:02d}-{calendar.monthrange(y,m)[1]:02d}'


def abstain(reason):
    return {'status':'insufficient_evidence','reason':reason,'answer':'Cannot calculate from the available comparable verified evidence.'}


def calculate(hits,facts,ticker,metric,current,operation,previous=None,denominator_metric=None):
    kind,d=period_parts(current)
    if operation in ('yoy','qoq'):
        if previous is not None or denominator_metric is not None: raise ValueError('Comparison period is derived automatically')
        previous=previous_period(current,operation)
    elif operation=='difference':
        if not previous or denominator_metric is not None: raise ValueError('Difference requires --previous')
        pk,pd=period_parts(previous)
        if pk!=kind or pd>=d: raise ValueError('Compare earlier period of the same reporting frequency')
    elif operation=='ratio':
        if previous is not None or not denominator_metric or normalize(metric)==normalize(denominator_metric):
            raise ValueError('Ratio requires a distinct --denominator-metric, not --previous')
        previous=current
    else: raise ValueError('Unknown operation')
    pool=evidence(hits,facts)
    def select(m,p):
        return [f for f in pool if f['ticker']==ticker and normalize(f['metric'])==normalize(m) and f['period']==p and f['reporting_basis']=='consolidated']
    left=select(metric,current); right=select(denominator_metric if operation=='ratio' else metric,previous)
    if not left or not right: return abstain('missing_complete_operand')
    def signature(f):
        v=Decimal(f['value'])
        if not v.is_finite(): raise ValueError('Nonfinite financial value')
        return v,f['currency'],f['unit']
    if len({signature(f) for f in left})!=1 or len({signature(f) for f in right})!=1:
        return abstain('conflicting_evidence')
    # Conservative pilot: compare same source filing and same source row for time comparisons.
    pairs=[(a,b) for a in left for b in right if a['slot_id']==b['slot_id'] and a['sha256']==b['sha256'] and (operation=='ratio' or a['benchmark_case_id']==b['benchmark_case_id'])]
    if not pairs: return abstain('different_source_or_row_requires_comparability_review')
    a,b=pairs[0]; av,ac,au=signature(a); bv,bc,bu=signature(b)
    if (ac,au)!=(bc,bu) or (ac,au)!=('INR','crore'): return abstain('incompatible_or_unsupported_units')
    if operation!='difference' and bv<=0: return abstain('nonpositive_denominator')
    with localcontext() as ctx:
        ctx.prec=40
        delta=av-bv
        if operation=='difference': raw=delta; unit='INR crore'; formula='current - previous'
        elif operation=='ratio': raw=av/bv*100; unit='%'; formula='numerator / denominator * 100'
        else: raw=delta/bv*100; unit='%'; formula='(current - previous) / previous * 100'
        result=raw.quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)
    operands=[{**{k:f[k] for k in REF_KEYS},**{k:f[k] for k in ('metric','period','value','currency','unit','reporting_basis')}} for f in (a,b)]
    return {'status':'calculated','reason':'verified_comparable_operands','operation':operation,'formula':formula,'operands':operands,'result':str(result),'unit':unit,'answer':f'{ticker} | {operation} | {metric} | {current} vs {b["metric"]}, {previous} (consolidated): {result} {unit}. [{a["slot_id"]}, PDF p. {a["pdf_page"]}; {b["slot_id"]}, PDF p. {b["pdf_page"]}]'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--trace',type=Path,required=True); p.add_argument('--ticker',required=True,choices=sorted(set(ALIASES.values())))
    p.add_argument('--metric',required=True); p.add_argument('--current',required=True)
    p.add_argument('--operation',required=True,choices=['yoy','qoq','difference','ratio']); p.add_argument('--previous'); p.add_argument('--denominator-metric')
    a=p.parse_args(); trace=json.loads(a.trace.read_text()); facts=load_facts(INPUT)
    if trace['rights_status']!='pending_review' or trace['cloud_ingestion_allowed'] is not False: raise ValueError('Unexpected rights status')
    if trace['ticker_filter'] not in (None,a.ticker): raise ValueError('Trace company filter mismatch')
    summary=json.loads((ROOT/'data/processed/embeddings/v1/embedding_summary.json').read_text())
    if digest(summary)!=trace['embedding_summary_sha256']: raise ValueError('Stale trace')
    outputs={}
    for s in STRATEGIES:
        chunks=json.loads((ROOT/'data/processed/chunking/v1'/f'{s}_chunks.json').read_text())
        if digest(chunks)!=summary['strategies'][s]['input_sha256']: raise ValueError('Chunk fingerprint mismatch')
        index={c['chunk_id']:c for c in chunks}; hits=trace['strategies'][s]['results']
        for h in hits:
            c=index.get(h['chunk_id'])
            if c is None or any(h[k]!=c[k] for k in ('text','complete_fact_ids','partial_fact_ids','source_refs')): raise ValueError('Trace/chunk mismatch')
        outputs[s]=calculate(hits,facts,a.ticker,a.metric,a.current,a.operation,a.previous,a.denominator_metric)
        print(f'{s}: {outputs[s]["status"]} | {outputs[s]["reason"]}\n  {outputs[s]["answer"]}')
    req={k:v for k,v in vars(a).items() if k!='trace'}
    record={'request':req,'retrieval_trace':str(a.trace),'retrieval_trace_sha256':digest(trace),'calculation_version':'local-decimal-v1','rights_status':'pending_review','cloud_ingestion_allowed':False,'strategies':outputs}
    out=ROOT/'data/processed/calculations/v1'; out.mkdir(parents=True,exist_ok=True)
    path=out/f'calc_{digest([req,digest(trace)])[:16]}.json'; path.write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')
    print('Output:',path); print('Local only. No API calls or database writes.')

if __name__=='__main__':
    try: main()
    except (ValueError,OSError,KeyError,TypeError,ArithmeticError) as e: raise SystemExit(f'Calculation stopped: {e}') from e
