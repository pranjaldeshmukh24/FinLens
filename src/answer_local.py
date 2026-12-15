"""Step 27A: narrow, evidence-gated local answer rendering from Step 26 traces."""
import argparse
import calendar
import json
import re
from decimal import Decimal
from pathlib import Path
from chunk_verified_facts import ROOT, INPUT, load_facts, fact_line, digest

STRATEGIES = ('fixed_size', 'financial_row_aware')
ALIASES = {'TCS':'TCS', 'TATA CONSULTANCY SERVICES':'TCS', 'HUL':'HINDUNILVR',
           'HINDUSTAN UNILEVER':'HINDUNILVR', 'HINDUNILVR':'HINDUNILVR',
           'HDFC BANK':'HDFCBANK', 'HDFCBANK':'HDFCBANK', 'RELIANCE INDUSTRIES':'RELIANCE',
           'RELIANCE':'RELIANCE', 'MARUTI SUZUKI':'MARUTI', 'MARUTI':'MARUTI'}
REF_KEYS = ('fact_id','ticker','slot_id','pdf_page','sha256','source_url','source_locator','benchmark_case_id')

def normalize(text):
    return ' '.join(text.casefold().split())

def parse(query):
    # Deliberately limited grammar: no free-form intent inference, advice or calculations.
    pattern = '|'.join(re.escape(x) for x in sorted(ALIASES, key=len, reverse=True))
    m = re.fullmatch(r'what (?:was|were|is|are) ('+pattern+r')\s+([^?\n]+)\??',query.strip(),re.I)
    if not m: return None
    ticker=ALIASES[m.group(1).upper()]; rest=m.group(2).strip()
    p=re.fullmatch(r'(.+?)\s+in\s+(?:(Q[1-4])\s+)?FY(20\d\d)[-–](\d{2}|20\d\d)',rest,re.I)
    if not p: return {'ticker':ticker,'metric':rest,'period':None}
    year=int(p.group(3)); end=int(p.group(4)); end=end if end>=2000 else 2000+end
    if end!=year+1: return None
    q=p.group(2)
    if q:
        month={'Q1':6,'Q2':9,'Q3':12,'Q4':3}[q.upper()]; y=end if month==3 else year
        period=f'quarter ended {y}-{month:02d}-{calendar.monthrange(y,month)[1]:02d}'
    else: period=f'year ended {end}-03-31'
    return {'ticker':ticker,'metric':p.group(1).strip(),'period':period}

def evidence(hits, facts):
    lookup={f['fact_id']:f for f in facts}; result={}
    for hit in hits:
        refs={r['fact_id']:r for r in hit['source_refs']}
        for fid in hit['complete_fact_ids']:
            if fid in hit['partial_fact_ids']: raise ValueError('Fact listed as complete and partial')
            f=lookup.get(fid)
            if f is None or refs.get(fid)!={k:f[k] for k in REF_KEYS} or fact_line(f) not in hit['text']:
                raise ValueError('Retrieved fact or source reference does not match verified dataset')
            result[fid]=f
    return list(result.values())

def answer(query, hits, facts, ticker_filter=None):
    request=parse(query)
    def abstain(reason, status='insufficient_evidence'):
        return {'status':status,'reason':reason,'answer':'I cannot answer this question from the available verified evidence.'}
    if not request: return abstain('unsupported_question_format','unsupported')
    ticker=request['ticker']
    if ticker_filter and ticker_filter!=ticker: return abstain('company_filter_mismatch')
    if not hits: return abstain('no_retrieved_chunks')
    available=[f for f in evidence(hits,facts) if f['ticker']==ticker]
    if not available: return abstain('no_complete_company_evidence')
    if not request['period']: return abstain('missing_or_unsupported_period','clarification_required')
    matching=[f for f in available if normalize(f['metric'])==normalize(request['metric'])
              and f['period']==request['period'] and f['reporting_basis']=='consolidated']
    if not matching: return abstain('no_exact_metric_period_basis_match')
    if len({(Decimal(f['value']),f['currency'],f['unit']) for f in matching})!=1:
        return abstain('conflicting_evidence')
    f=matching[0]; val=format(Decimal(f['value']),',f'); citations=[{k:x[k] for k in REF_KEYS} for x in matching]
    return {'status':'answered','reason':'exact_verified_fact_match','answer':f"{ticker} — {f['metric']}, {f['period']} (consolidated): {f['currency']} {val} {f['unit']}. [{f['slot_id']}, PDF p. {f['pdf_page']}]",'citations':citations,'fact_ids':[x['fact_id'] for x in matching]}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--trace',type=Path,required=True); a=p.parse_args()
    trace=json.loads(a.trace.read_text()); facts=load_facts(INPUT)
    if trace['rights_status']!='pending_review' or trace['cloud_ingestion_allowed'] is not False: raise ValueError('Unexpected rights status')
    summary=json.loads((ROOT/'data/processed/embeddings/v1/embedding_summary.json').read_text())
    if digest(summary)!=trace['embedding_summary_sha256']: raise ValueError('Stale retrieval trace; rerun Step 26')
    outputs={}
    for s in STRATEGIES:
        chunks=json.loads((ROOT/'data/processed/chunking/v1'/f'{s}_chunks.json').read_text())
        if digest(chunks)!=summary['strategies'][s]['input_sha256']: raise ValueError('Chunk fingerprint mismatch')
        index={c['chunk_id']:c for c in chunks}; hits=trace['strategies'][s]['results']
        for h in hits:
            c=index.get(h['chunk_id'])
            if c is None or any(h[k]!=c[k] for k in ('text','complete_fact_ids','partial_fact_ids','source_refs')): raise ValueError('Trace/chunk mismatch')
        outputs[s]=answer(trace['query'],hits,facts,trace['ticker_filter'])
        print(f"{s}: {outputs[s]['status']} | {outputs[s]['reason']}\n  {outputs[s]['answer']}")
    out=ROOT/'data/processed/answers/v1'; out.mkdir(parents=True,exist_ok=True)
    path=out/f'answer_{digest(trace)[:16]}.json'
    path.write_text(json.dumps({'query':trace['query'],'retrieval_trace':str(a.trace),'retrieval_trace_sha256':digest(trace),'answer_mode':'local_template_v1','rights_status':'pending_review','cloud_ingestion_allowed':False,'strategies':outputs},ensure_ascii=False,indent=2)+'\n')
    print('Output:',path); print('Local template only. No LLM, API calls or database writes.')

if __name__=='__main__':
    try: main()
    except (ValueError,OSError,KeyError,TypeError) as e: raise SystemExit(f'Answer stopped: {e}') from e
