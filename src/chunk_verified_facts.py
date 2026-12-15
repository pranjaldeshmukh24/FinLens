"""Local-only chunking pilot. Never sends facts to any external service."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'BAAI/bge-small-en-v1.5'
LIMIT = 512
INPUT = ROOT / 'data/processed/validation/v4/local_verified_facts.json'
OUT = ROOT / 'data/processed/chunking/v1'


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def load_facts(path):
    if not path.is_file():
        raise ValueError(f'Missing {path}. Run python src/validate_extraction_v4.py first.')
    facts = json.loads(path.read_text())
    if not isinstance(facts, list) or not facts:
        raise ValueError('Expected a nonempty list of verified facts.')
    required = ('slot_id','ticker','metric','period','value','currency','unit','reporting_basis',
                'source_url','pdf_page','sha256','source_locator','benchmark_case_id')
    seen = set()
    result = []
    for f in facts:
        if any(f.get(k) is None or f.get(k)=='' for k in required):
            raise ValueError('Missing required financial/source metadata.')
        if (f.get('quality_status') != 'sample_verified_local' or f.get('rights_status') != 'pending_review'
                or f.get('cloud_ingestion_allowed') is not False):
            raise ValueError('Unexpected review/rights status; only the local V4 validation output is supported.')
        key = (f['slot_id'],f['benchmark_case_id'],f['period'])
        if key in seen:
            raise ValueError(f'Duplicate fact: {key}')
        seen.add(key)
        result.append({**f, 'fact_id':digest({k:f[k] for k in required})})
    return result


def fact_line(f):
    return (f"Company: {f['ticker']} | Metric: {f['metric']} | Period: {f['period']} | "
            f"Value: {f['value']} {f['currency']} {f['unit']} | Basis: {f['reporting_basis']}")


def serialize(facts):
    text=''; spans=[]
    for f in facts:
        if text: text+='\n'
        start=len(text); text+=fact_line(f); spans.append((start,len(text),f))
    return text,spans


def count(tok,text,special=True):
    return len(tok(text,add_special_tokens=special,truncation=False,verbose=False)['input_ids'])


def make_chunk(tok, strategy, text, spans, start, end, ordinal):
    touched=[(a,b,f) for a,b,f in spans if a<end and b>start]
    complete=[f['fact_id'] for a,b,f in touched if start<=a and b<=end]
    refs=[{k:f[k] for k in ('fact_id','ticker','slot_id','pdf_page','sha256','source_url','source_locator','benchmark_case_id')}
          for a,b,f in touched]
    content=text[start:end]
    n=count(tok,content)
    if not content.strip() or n>LIMIT: raise ValueError('Empty or oversized chunk')
    return {'chunk_id':digest([strategy,refs,ordinal,content]),'strategy':strategy,
            'text':content,'token_count_including_special':n,
            'token_count_content':count(tok,content,False),'source_refs':refs,
            'complete_fact_ids':complete,
            'partial_fact_ids':[r['fact_id'] for r in refs if r['fact_id'] not in complete],
            'quality_status':'sample_verified_local','rights_status':'pending_review',
            'cloud_ingestion_allowed':False,'tokenizer':MODEL}


def fixed(tok, facts, budget, overlap):
    groups=defaultdict(list)
    for f in facts: groups[f['slot_id']].append(f)
    chunks=[]
    for fs in groups.values():
        text,spans=serialize(fs)
        offsets=tok(text,add_special_tokens=False,return_offsets_mapping=True,truncation=False,verbose=False)['offset_mapping']
        if not offsets: raise ValueError('Empty tokenizer offsets')
        i=0
        while i<len(offsets):
            j=min(i+budget,len(offsets))
            a=0 if i==0 else offsets[i][0]
            while j>i:
                b=len(text) if j==len(offsets) else offsets[j-1][1]
                if b>a and count(tok,text[a:b])<=LIMIT: break
                j-=1
            if j<=i: raise ValueError('Cannot fit token span')
            chunks.append(make_chunk(tok,'fixed_size',text,spans,a,b,len(chunks)))
            if j==len(offsets): break
            i=max(i+1,j-overlap)
    return chunks


def row_aware(tok,facts):
    groups=defaultdict(list)
    for f in facts: groups[(f['slot_id'],f['benchmark_case_id'])].append(f)
    chunks=[]
    def emit(batch):
        text,spans=serialize(batch)
        chunks.append(make_chunk(tok,'financial_row_aware',text,spans,0,len(text),len(chunks)))
    for fs in groups.values():
        batch=[]
        for f in fs:
            if count(tok,fact_line(f))>LIMIT: raise ValueError('Single fact exceeds token limit; review manually.')
            text,_=serialize(batch+[f])
            if batch and count(tok,text)>LIMIT:
                emit(batch); batch=[]
            batch.append(f)
        if batch: emit(batch)
    return chunks


def stats(chunks,facts):
    all_ids={f['fact_id'] for f in facts}
    complete={i for c in chunks for i in c['complete_fact_ids']}
    touched={r['fact_id'] for c in chunks for r in c['source_refs']}
    return {'chunks':len(chunks),'unique_facts':len(all_ids),'facts_touched':len(touched),
            'facts_complete_in_at_least_one_chunk':len(complete),
            'chunks_with_partial_facts':sum(bool(c['partial_fact_ids']) for c in chunks),
            'partial_fact_occurrences':sum(len(c['partial_fact_ids']) for c in chunks),
            'average_tokens_including_special':round(mean(c['token_count_including_special'] for c in chunks),2),
            'max_tokens_including_special':max(c['token_count_including_special'] for c in chunks)}


def run(tok,facts,out):
    if not tok.is_fast: raise ValueError('Fast tokenizer required for character offsets.')
    budget=LIMIT-tok.num_special_tokens_to_add(pair=False)
    overlap=round(budget*.10)
    if not 0<overlap<budget: raise ValueError('Invalid token budget.')
    variants={'fixed_size':fixed(tok,facts,budget,overlap),'financial_row_aware':row_aware(tok,facts)}
    summary={'model':MODEL,'limit_including_special':LIMIT,'content_budget':budget,'fixed_overlap':overlap,
             'input_facts':len(facts),'companies':len({f['ticker'] for f in facts}),
             'input_rows':len({(f['slot_id'],f['benchmark_case_id']) for f in facts}),
             'input_fingerprint':digest(facts),'rights_status':'pending_review','cloud_ingestion_allowed':False,
             'strategies':{k:stats(v,facts) for k,v in variants.items()}}
    for name,s in summary['strategies'].items():
        if s['facts_touched']!=len(facts): raise ValueError(f'Coverage failure: {name}')
    if summary['strategies']['financial_row_aware']['facts_complete_in_at_least_one_chunk']!=len(facts):
        raise ValueError('Row-aware complete fact coverage failure.')
    out.mkdir(parents=True,exist_ok=True)
    for k,v in variants.items():
        (out/(k+'_chunks.json')).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
    (out/'chunking_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(f"Input: {len(facts)} facts | {summary['companies']} companies | {summary['input_rows']} source rows")
    print(f'Content budget: {budget} | overlap: {overlap} | maximum total tokens: {LIMIT}')
    for k,s in summary['strategies'].items():
        print(f"{k}: {s['chunks']} chunks | {s['facts_complete_in_at_least_one_chunk']}/{len(facts)} complete facts | {s['chunks_with_partial_facts']} chunks with partial facts | max tokens {s['max_tokens_including_special']}")
    print('Output:',out)
    print('Local only. No embeddings, API calls or database writes. Retrieval accuracy not measured.')
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-input',action='store_true',help='Validate local input without loading tokenizer')
    args=parser.parse_args()
    try:
        facts=load_facts(INPUT)
        if args.check_input:
            print(f'Input ready: {len(facts)} local sample-verified facts.'); return
        from transformers import AutoTokenizer
        try:
            tok=AutoTokenizer.from_pretrained(MODEL,use_fast=True,local_files_only=True)
        except OSError as e:
            raise ValueError('BGE tokenizer not found in local cache. Run the existing embedding test to cache the model, then retry.') from e
        run(tok,facts,OUT)
    except (ValueError, OSError, ImportError) as e:
        raise SystemExit(f'Chunking stopped: {e}') from e


if __name__=='__main__': main()
