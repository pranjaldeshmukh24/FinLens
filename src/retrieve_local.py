"""Step 26: local cosine retrieval; no external model or database calls."""
import argparse
import json
from pathlib import Path
import time
import numpy as np
from embed_chunks import MODEL, DIM, LIMIT, STRATEGIES, digest, validate_chunks

ROOT = Path(__file__).resolve().parents[1]
IN = ROOT / 'data/processed/embeddings/v1'
CHUNKS = ROOT / 'data/processed/chunking/v1'
OUT = ROOT / 'data/processed/retrieval/v1'
PREFIX = 'Represent this sentence for searching relevant passages: '


def load_index(folder, chunk_folder, strategy, summary):
    records = json.loads((folder / f'{strategy}_embeddings.json').read_text())
    originals = json.loads((chunk_folder / f'{strategy}_chunks.json').read_text())
    validate_chunks(originals, strategy)
    if len(records) != len(originals) or not records:
        raise ValueError(f'{strategy}: record count mismatch')
    if digest(originals) != summary['strategies'][strategy]['input_sha256']:
        raise ValueError('Embedding input fingerprint mismatch')
    for r, c in zip(records, originals):
        if any(r.get(k) != v for k,v in c.items()):
            raise ValueError('Embedding/chunk metadata mismatch')
        if (r.get('embedding_model') != MODEL or r.get('embedding_dimensions') != DIM
                or r.get('embedding_normalized') is not True):
            raise ValueError('Unexpected embedding metadata')
        refs = {x['fact_id'] for x in r['source_refs']}
        complete, partial = set(r['complete_fact_ids']), set(r['partial_fact_ids'])
        if complete & partial or complete | partial != refs:
            raise ValueError('Inconsistent fact references')
    vectors = np.asarray([r['embedding'] for r in records], dtype=np.float32)
    if vectors.shape != (len(records), DIM) or not np.isfinite(vectors).all():
        raise ValueError('Invalid vector matrix')
    if not np.allclose(np.linalg.norm(vectors,axis=1),1,atol=1e-5,rtol=0):
        raise ValueError('Vectors are not normalized')
    return records, vectors


def rank(records, vectors, query_vector, k=5, ticker=None):
    if k < 1:
        raise ValueError('top-k must be positive')
    q = np.asarray(query_vector,dtype=np.float32)
    if q.shape != (DIM,) or not np.isfinite(q).all() or not np.isclose(np.linalg.norm(q),1,atol=1e-5,rtol=0):
        raise ValueError('Invalid normalized query vector')
    # All chunks in this pilot are scoped to a single ticker.
    candidates = [i for i,r in enumerate(records) if ticker is None or
                  {x['ticker'] for x in r['source_refs']} == {ticker}]
    if not candidates:
        return []
    scores = vectors[candidates] @ q
    ordered = sorted(zip(candidates,scores), key=lambda x:(-float(x[1]),records[x[0]]['chunk_id']))[:k]
    results=[]
    for rank_number,(i,score) in enumerate(ordered,1):
        r=records[i]
        results.append({'rank':rank_number,'cosine_similarity':float(score),'chunk_id':r['chunk_id'],
                        'text':r['text'],'token_count':r['token_count_including_special'],
                        'complete_fact_ids':r['complete_fact_ids'],'partial_fact_ids':r['partial_fact_ids'],
                        'source_refs':r['source_refs']})
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--query',default='What was TCS revenue from operations in Q4 FY2025-26?')
    parser.add_argument('--top-k',type=int,default=5)
    parser.add_argument('--ticker',choices=['TCS','HINDUNILVR','HDFCBANK','RELIANCE','MARUTI'])
    args=parser.parse_args()
    if not args.query.strip() or args.top_k < 1: raise ValueError('Nonempty query and positive top-k required')
    summary=json.loads((IN/'embedding_summary.json').read_text())
    if summary['model'] != MODEL or summary['dimensions'] != DIM or summary['normalized'] is not True or summary['cloud_ingestion_allowed'] is not False:
        raise ValueError('Unexpected embedding summary')
    indexes={s:load_index(IN,CHUNKS,s,summary) for s in STRATEGIES}
    coverage=[{i for r in records for i in r['complete_fact_ids']} for records,_ in indexes.values()]
    if coverage[0] != coverage[1]: raise ValueError('Different complete fact coverage')
    from sentence_transformers import SentenceTransformer
    from importlib.metadata import version
    for package,key in [('sentence-transformers','sentence_transformers_version'),('transformers','transformers_version')]:
        if version(package)!=summary[key]: raise ValueError(f'{package} version changed; regenerate embeddings first')
    model=SentenceTransformer(MODEL,device='cpu',local_files_only=True)
    if model.max_seq_length != LIMIT: raise ValueError('Model token limit changed')
    text=PREFIX+args.query.strip()
    n=len(model.tokenizer(text,add_special_tokens=True,truncation=False,verbose=False)['input_ids'])
    if n>LIMIT: raise ValueError('Query would be truncated; shorten it')
    start=time.perf_counter()
    q=model.encode(text,normalize_embeddings=True,convert_to_numpy=True,show_progress_bar=False)
    encoding=time.perf_counter()-start
    trace={'query':args.query,'ticker_filter':args.ticker,'top_k':args.top_k,'embedding_model':MODEL,
           'query_prefix':PREFIX,'query_encoding_seconds':encoding,'embedding_summary_sha256':digest(summary),
           'rights_status':'pending_review','cloud_ingestion_allowed':False,'strategies':{}}
    print(f'Query: {args.query}\nFilter: {args.ticker or "none"} | top-k: {args.top_k} | query encoding: {encoding:.4f}s')
    for s,(records,vectors) in indexes.items():
        start=time.perf_counter(); hits=rank(records,vectors,q,args.top_k,args.ticker); elapsed=time.perf_counter()-start
        trace['strategies'][s]={'search_seconds':elapsed,'results':hits}
        print(f'\n{s}: {len(hits)} results | search {elapsed:.6f}s')
        for hit in hits:
            sources=', '.join(sorted({f"{r['ticker']} p{r['pdf_page']}" for r in hit['source_refs']}))
            preview=' '.join(hit['text'].split())[:150]
            print(f"  {hit['rank']}. {hit['cosine_similarity']:.4f} | {sources} | {len(hit['complete_fact_ids'])} complete, {len(hit['partial_fact_ids'])} partial facts")
            print(f'     {preview}')
        if not hits: print('  No indexed evidence for filter; do not infer an answer.')
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/f"query_{digest([args.query,args.ticker,args.top_k,digest(summary)])[:16]}.json"
    path.write_text(json.dumps(trace,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print('\nTrace:',path)
    print('Local only. No LLM answer, API calls or database writes. Similarity is not accuracy.')

if __name__=='__main__':
    try: main()
    except (ValueError,OSError,ImportError,KeyError) as e: raise SystemExit(f'Retrieval stopped: {e}') from e
