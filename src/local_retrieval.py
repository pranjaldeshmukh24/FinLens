"""Step 33: immutable local SQLite evidence store and explicit retrieval lanes."""
import argparse
from contextlib import closing
import json
import math
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

try:
    from . import build_local_embeddings as emb
except ImportError:
    import build_local_embeddings as emb

prep = emb.prep
require = prep.require
OUTPUT = prep.OUTPUT / 'local_retrieval_v1'
MODEL_DIGEST = '2751acc8d93ce950bc85f7e94de2130ae104699609620e5862c0d8c8406233f0'
ROWS_DIGEST = '7855fcadf66ae73068fcc3b6e6e32450fb5514c4c53e4460ff9ef74a98f59cf5'
FIN_FIELDS = ('ticker','metric','period_end','duration_months','basis','evidence_type')
ROW_FIELDS = ('chunk_id','evidence_id','ticker','financial_year','topic','category','basis','source_path','source_sha256','locator','text_sha256','passage_sha256','manifest_sha256','candidate_sha256','decision_sha256','retrieval_lane','allowed_mode','approved_for_local_retrieval','verified_fact')


def validate_vector(v):
    require(isinstance(v,list) and len(v)==emb.DIM and all(type(x) in (float,int) and math.isfinite(x) for x in v), 'Invalid vector shape or component.')
    require(abs(math.sqrt(math.fsum(x*x for x in v))-1)<=1e-5, 'Vector not normalized.')


def validate_bundle(chunks,rows,info,summary):
    narratives=emb.select_narratives(chunks)
    require(prep.canonical_hash(info)==MODEL_DIGEST, 'Model metadata digest mismatch.')
    require(prep.canonical_hash(rows)==ROWS_DIGEST, 'Embedding rows digest mismatch.')
    require(info['model_id']==emb.MODEL and info['revision']==emb.REVISION and info['dimension']==emb.DIM and info['max_input_tokens']==emb.LIMIT and info['normalized'] is True and info['query_prefix']==emb.QUERY_PREFIX, 'Wrong model configuration.')
    require(len(rows)==len(narratives)==5,'Narrative coverage mismatch.')
    for c,r in zip(narratives,rows):
        require(all(r[k]==c[k] for k in set(ROW_FIELDS)|set(prep.FLAGS)), 'Embedding metadata mismatch.')
        require(r['model_id']==emb.MODEL and r['model_revision']==emb.REVISION and r['model_metadata_sha256']==MODEL_DIGEST and r['dimension']==emb.DIM, 'Wrong embedding model.')
        require(r['embedding_id']==prep.canonical_hash({k:v for k,v in r.items() if k!='embedding_id'}), 'Embedding ID mismatch.')
        require(type(r['token_count']) is int and 0<r['token_count']<=emb.LIMIT, 'Invalid token count.')
        validate_vector(r['vector'])
    expected={'version':'mvp-local-embedding-summary-v1','chunks_sha256':emb.CHUNKS_DIGEST,'manifest_sha256':emb.chunking.MANIFEST_DIGEST,'packet_sha256':emb.approval.PACKET_DIGEST,'model_id':emb.MODEL,'model_revision':emb.REVISION,'model_metadata_sha256':MODEL_DIGEST,'embedding_dimensions':emb.DIM,'max_model_tokens':emb.LIMIT,'max_input_tokens':max(r['token_count'] for r in rows),'min_input_tokens':min(r['token_count'] for r in rows),'tokens_by_company':{r['ticker']:r['token_count'] for r in rows},'narrative_chunks_embedded':5,'structured_chunks_not_embedded':10,'embeddings_generated':5,'truncated_passages':0,'unit_normalized_vectors':5,'embedding_rows_sha256':ROWS_DIGEST,'approved_for_local_retrieval':15,'unreviewed_excluded':236,'held_excluded':45,'source_files_hash_checked':75,'approved_for_ingestion':0,'verified_facts':0,'calculation_allowed':0,'cross_period_calculation_allowed':0,'cross_company_comparison_allowed':0,'cloud_ingestion_allowed':False,'independent_human_review':False,'vector_records_written':0,'network_calls':0}
    require(emb.approval.same(summary,expected), 'Embedding summary mismatch.')


def load_bundle(root):
    chunks=emb.load_chunks(root)
    folder=root/emb.OUTPUT
    rows,info,summary=(prep.read_json(folder/n) for n in ('embeddings.json','model_metadata.json','summary.json'))
    validate_bundle(chunks,rows,info,summary)
    return chunks,rows,info


def dump(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,allow_nan=False)


def write_db(path,chunks,rows):
    require(not path.exists(),'Database already exists.')
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('CREATE TABLE chunks (chunk_id TEXT PRIMARY KEY, ticker TEXT NOT NULL, kind TEXT NOT NULL, metric TEXT, period_end TEXT, duration_months INTEGER, basis TEXT NOT NULL, evidence_type TEXT NOT NULL, payload TEXT NOT NULL)')
        db.execute('CREATE INDEX exact_lookup ON chunks(ticker,kind,metric,period_end,duration_months,basis,evidence_type)')
        db.execute('CREATE TABLE embeddings (chunk_id TEXT PRIMARY KEY REFERENCES chunks(chunk_id), payload TEXT NOT NULL)')
        db.execute('PRAGMA foreign_keys=ON')
        db.executemany('INSERT INTO chunks VALUES (?,?,?,?,?,?,?,?,?)', [(c['chunk_id'],c['ticker'],c['chunk_kind'],c.get('metric'),c.get('period_end'),c.get('duration_months'),c['basis'],c['evidence_type'],dump(c)) for c in chunks])
        db.executemany('INSERT INTO embeddings VALUES (?,?)',[(r['chunk_id'],dump(r)) for r in rows])


def verify_db(db,chunks,rows):
    expected={c['chunk_id']:(c['ticker'],c['chunk_kind'],c.get('metric'),c.get('period_end'),c.get('duration_months'),c['basis'],c['evidence_type'],dump(c)) for c in chunks}
    actual={r[0]:r[1:] for r in db.execute('SELECT chunk_id,ticker,kind,metric,period_end,duration_months,basis,evidence_type,payload FROM chunks')}
    require(actual==expected,'Database chunks differ from authorized snapshot.')
    require(dict(db.execute('SELECT chunk_id,payload FROM embeddings'))=={r['chunk_id']:dump(r) for r in rows},'Database vectors differ from embedding snapshot.')


def read_db(path):
    require(path.is_file(),'Local retrieval database missing.')
    return sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)


def financial(db,ticker,metric,period_end,duration_months,basis,evidence_type,scope=None,reporting_version=None):
    args=(ticker,metric,period_end,duration_months,basis,evidence_type)
    matches=[json.loads(r[0]) for r in db.execute("SELECT payload FROM chunks WHERE kind='structured_financial_record' AND ticker=? AND metric=? AND period_end=? AND duration_months=? AND basis=? AND evidence_type=?",args)]
    matches=[c for c in matches if (scope is None or c['operations_scope']==scope) and (reporting_version is None or c['reporting_version']==reporting_version)]
    if len(matches)!=1:
        return {'status':'insufficient_evidence' if not matches else 'ambiguous_evidence','matches':len(matches),'evidence':[]}
    return {'status':'exact_match','evidence':matches,'interpretation':'as_reported_lookup_only_not_independently_verified'}


def narrative(db,query_vector,ticker,top_k=3,year=None):
    import numpy as np
    validate_vector(query_vector)
    require(type(top_k) is int and 1<=top_k<=5,'top_k must be 1 through 5.')
    require(ticker in emb.approval.COMPANIES,'A supported company filter is required.')
    candidates=[]
    for payload,vector in db.execute("SELECT c.payload,e.payload FROM chunks c JOIN embeddings e ON c.chunk_id=e.chunk_id WHERE c.kind='narrative_passage' AND c.ticker=?",(ticker,)):
        c,r=json.loads(payload),json.loads(vector)
        if year is not None and c['financial_year']!=year: continue
        v=r['vector']; validate_vector(v)
        a,b=np.asarray(query_vector,dtype=np.float64),np.asarray(v,dtype=np.float64)
        score=float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)))
        candidates.append({'cosine_similarity':max(-1.,min(1.,score)), 'evidence':c})
    candidates.sort(key=lambda x:(-x['cosine_similarity'],x['evidence']['chunk_id']))
    return {'status':'retrieval_candidates_only' if candidates else 'insufficient_evidence','candidates':candidates[:top_k],'threshold_calibrated':False,'interpretation':'Similarity is not answerability; attributed commentary only.'}


def encode_query(text,tokenizer,model):
    import numpy as np
    require(isinstance(text,str) and bool(text.strip()),'Query is empty.')
    full=emb.QUERY_PREFIX+text.strip()
    count=len(tokenizer(full,add_special_tokens=True,truncation=False)['input_ids'])
    require(0<count<=emb.LIMIT,'Query exceeds model token limit.')
    matrix=np.asarray(model.encode([full],batch_size=1,show_progress_bar=False,convert_to_numpy=True,normalize_embeddings=True,prompt=''))
    require(matrix.shape==(1,emb.DIM),'Unexpected query embedding shape.')
    v=matrix[0].tolist(); validate_vector(v); return v


def build(root):
    out=root/OUTPUT
    require(not out.exists(),'Retrieval output already exists; preserve it.')
    chunks,rows,info=load_bundle(root)
    temp=Path(tempfile.mkdtemp(prefix='.retrieval-',dir=out.parent))
    try:
        path=temp/'evidence.sqlite3'
        write_db(path,chunks,rows)
        with closing(read_db(path)) as db, db:
            verify_db(db,chunks,rows)
            for c in chunks:
                if c['chunk_kind']=='structured_financial_record':
                    result=financial(db,*(c[k] for k in FIN_FIELDS),scope=c['operations_scope'],reporting_version=c['reporting_version'])
                    require(result['status']=='exact_match' and result['evidence']==[c],'Exact lookup round-trip failed.')
            for r in rows:
                result=narrative(db,r['vector'],r['ticker'],1,r['financial_year'])
                require(result['candidates'][0]['evidence']['chunk_id']==r['chunk_id'],'Vector round-trip failed.')
        summary={'version':'mvp-local-retrieval-summary-v1','chunks_sha256':emb.CHUNKS_DIGEST,'embedding_rows_sha256':ROWS_DIGEST,'model_metadata_sha256':MODEL_DIGEST,'database_sha256':prep.file_hash(path),'structured_records':10,'vector_records_written':5,'embedding_dimensions':emb.DIM,'exact_lookup_round_trips_passed':10,'vector_self_lookup_round_trips_passed':5,'approved_for_local_retrieval':15,'unreviewed_excluded':236,'held_excluded':45,'source_files_hash_checked':75,'approved_for_ingestion':0,'verified_facts':0,'calculation_allowed':0,'cross_period_calculation_allowed':0,'cross_company_comparison_allowed':0,'cloud_ingestion_allowed':False,'independent_human_review':False,'network_calls':0,'threshold_calibrated':False,'natural_language_routing_implemented':False}
        emb.dashboard.atomic_json(temp/'summary.json',summary)
        temp.rename(out)
    finally:
        if temp.exists(): shutil.rmtree(temp)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local-use-confirmed',action='store_true')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('build')
    f=sub.add_parser('financial')
    f.add_argument('--ticker',required=True,choices=sorted(emb.approval.COMPANIES))
    f.add_argument('--metric',required=True); f.add_argument('--period-end',required=True)
    f.add_argument('--duration-months',required=True,type=int); f.add_argument('--basis',required=True)
    f.add_argument('--evidence-type',required=True,choices=['annual','quarterly'])
    f.add_argument('--scope'); f.add_argument('--reporting-version')
    n=sub.add_parser('narrative'); n.add_argument('--ticker',required=True,choices=sorted(emb.approval.COMPANIES)); n.add_argument('--query',required=True); n.add_argument('--year'); n.add_argument('--top-k',type=int,default=3)
    args=p.parse_args()
    if not args.local_use_confirmed: p.error('Local use confirmation is required.')
    sys.addaudithook(emb.block_network)
    root=Path.cwd().resolve()
    try:
        if args.command=='build': result=build(root)
        else:
            chunks,rows,info=load_bundle(root)
            path=root/OUTPUT/'evidence.sqlite3'
            require(prep.file_hash(path)==prep.read_json(root/OUTPUT/'summary.json')['database_sha256'],'Database file hash mismatch.')
            with closing(read_db(path)) as db, db:
                verify_db(db,chunks,rows)
                if args.command=='financial': result=financial(db,*(getattr(args,k) for k in FIN_FIELDS),scope=args.scope,reporting_version=args.reporting_version)
                else:
                    tokenizer,model,actual=emb.offline_model()
                    require(emb.approval.same(actual,info),'Cached model or runtime metadata changed since embedding generation.')
                    result=narrative(db,encode_query(args.query,tokenizer,model),args.ticker,args.top_k,args.year)
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError,sqlite3.Error) as exc: p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__': main()
