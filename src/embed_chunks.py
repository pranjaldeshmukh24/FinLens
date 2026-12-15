"""Embed both Step 24 chunk variants locally; never send corpus data to cloud."""
import json
import hashlib
import time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
IN = ROOT / 'data/processed/chunking/v1'
OUT = ROOT / 'data/processed/embeddings/v1'
MODEL = 'BAAI/bge-small-en-v1.5'
LIMIT = 512
DIM = 384
STRATEGIES = ('fixed_size', 'financial_row_aware')

def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def validate_chunks(chunks, strategy):
    if not isinstance(chunks, list) or not chunks:
        raise ValueError(f'{strategy}: empty or invalid chunk list')
    ids = set()
    for c in chunks:
        if (c.get('strategy') != strategy or c.get('tokenizer') != MODEL
            or c.get('quality_status') != 'sample_verified_local'
            or c.get('rights_status') != 'pending_review'
            or c.get('cloud_ingestion_allowed') is not False):
            raise ValueError('Unexpected strategy, model, or review status')
        cid = c.get('chunk_id')
        if not cid or cid in ids or not c.get('text','').strip() or not c.get('source_refs'):
            raise ValueError('Missing or duplicate chunk identity, text or source reference')
        ids.add(cid)
        n = c.get('token_count_including_special')
        if not isinstance(n, int) or not 0 < n <= LIMIT:
            raise ValueError(f'Invalid token count for {cid}')

def embed_variant(model, chunks, strategy):
    validate_chunks(chunks, strategy)
    if model.max_seq_length != LIMIT or model.get_sentence_embedding_dimension() != DIM:
        raise ValueError('Unexpected model dimensions or token limit')
    texts = [c['text'] for c in chunks]
    for c in chunks:
        n = len(model.tokenizer(c['text'], add_special_tokens=True, truncation=False, verbose=False)['input_ids'])
        if n != c['token_count_including_special'] or n > LIMIT:
            raise ValueError('Token count changed or input would be truncated')
    start = time.perf_counter()
    vectors = np.asarray(model.encode(texts, batch_size=8, normalize_embeddings=True,
                                       convert_to_numpy=True, show_progress_bar=False), dtype=np.float32)
    seconds = time.perf_counter() - start
    if vectors.shape != (len(chunks), DIM) or not np.isfinite(vectors).all():
        raise ValueError(f'Invalid vector shape or non-finite value: {vectors.shape}')
    norms = np.linalg.norm(vectors, axis=1)
    if not np.allclose(norms, 1, atol=1e-5, rtol=0):
        raise ValueError('Non-unit embedding norm')
    records = [{**c, 'embedding': v.tolist(), 'embedding_model': MODEL,
                'embedding_dimensions': DIM, 'embedding_normalized': True} for c,v in zip(chunks,vectors)]
    stats = {'chunks':len(chunks),'shape':list(vectors.shape),'min_norm':float(norms.min()),
             'max_norm':float(norms.max()),'encoding_seconds':round(seconds,4),'input_sha256':digest(chunks)}
    return records, stats

def main():
    chunks = {s:json.loads((IN/f'{s}_chunks.json').read_text()) for s in STRATEGIES}
    for s,c in chunks.items(): validate_chunks(c,s)
    summary24 = json.loads((IN/'chunking_summary.json').read_text())
    for s,c in chunks.items():
        if len(c) != summary24['strategies'][s]['chunks']:
            raise ValueError('Chunk count differs from Step 24 summary')
    if {i for c in chunks[STRATEGIES[0]] for i in c['complete_fact_ids']} != {i for c in chunks[STRATEGIES[1]] for i in c['complete_fact_ids']}:
        raise ValueError('Strategies have different complete fact coverage')
    from sentence_transformers import SentenceTransformer
    from importlib.metadata import version
    model = SentenceTransformer(MODEL, device='cpu', local_files_only=True)
    results = {s:embed_variant(model,c,s) for s,c in chunks.items()}
    OUT.mkdir(parents=True,exist_ok=True)
    summary={'model':MODEL,'dimensions':DIM,'normalized':True,'device':'cpu','sentence_transformers_version':version('sentence-transformers'),
             'transformers_version':version('transformers'),'chunking_summary_sha256':digest(summary24),
             'rights_status':'pending_review','cloud_ingestion_allowed':False,'strategies':{}}
    for s,(records,stats) in results.items():
        (OUT/f'{s}_embeddings.json').write_text(json.dumps(records,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
        summary['strategies'][s]=stats
        print(f"{s}: {stats['shape']} | norms {stats['min_norm']:.6f}–{stats['max_norm']:.6f} | encoding {stats['encoding_seconds']:.4f}s")
    (OUT/'embedding_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('Output:',OUT)
    print('Local only. No API calls or database writes. Retrieval accuracy not measured.')

if __name__=='__main__':
    try: main()
    except (ValueError,OSError,ImportError,KeyError) as e: raise SystemExit(f'Embedding stopped: {e}') from e
