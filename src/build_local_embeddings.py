"""Step 32: offline embeddings for the five authorized narrative passages only."""
import argparse
import fcntl
import hashlib
import importlib.metadata
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

try:
    from . import build_local_chunks as chunking
except ImportError:
    import build_local_chunks as chunking

prep = chunking.prep
approval = chunking.approval
dashboard = chunking.dashboard
require = prep.require
OUTPUT = prep.OUTPUT / 'local_embeddings_v1'
CHUNKS_DIGEST = 'b08632d2fa26d31c9624ddca18004ea84960ab314d709bc0a41aea350c7ea447'
MODEL = 'BAAI/bge-small-en-v1.5'
REVISION = '5c38ec7c405ec4b44b94cc5a9bb96e735b38267a'
FILES = ('config.json','config_sentence_transformers.json','model.safetensors','modules.json','sentence_bert_config.json','special_tokens_map.json','tokenizer.json','tokenizer_config.json','vocab.txt','1_Pooling/config.json')
DIM = 384
LIMIT = 512
QUERY_PREFIX = 'Represent this sentence for searching relevant passages: '


def load_chunks(root):
    source = root / prep.PROPOSAL
    require(prep.file_hash(source/'eligible_candidates.json') == approval.ELIGIBLE_DIGEST, 'Eligible candidate file changed.')
    require(prep.file_hash(source/'held_candidates.json') == approval.HELD_DIGEST, 'Held candidate file changed.')
    packet = approval.pilot.load_packet(root)
    state = dashboard.read_state(root, packet)
    saved = prep.read_json(root/dashboard.OUTPUT/'summary.json')
    manifest = prep.read_json(root/approval.OUTPUT/'approval_manifest.json')
    summary = prep.read_json(root/approval.OUTPUT/'summary.json')
    chunking.validate_snapshot(packet,state,saved,manifest,summary)
    expected, expected_summary = chunking.make_chunks(packet,manifest)
    actual = prep.read_json(root/chunking.OUTPUT/'chunks.json')
    actual_summary = prep.read_json(root/chunking.OUTPUT/'summary.json')
    require(prep.canonical_hash(actual) == CHUNKS_DIGEST, 'Chunks differ from Step 31 snapshot.')
    require(approval.same(actual,expected) and approval.same(actual_summary,expected_summary), 'Chunks or summary differ from reconstructed authorization.')
    return actual


def select_narratives(chunks):
    require(prep.canonical_hash(chunks) == CHUNKS_DIGEST, 'Chunk snapshot hash mismatch.')
    require(len(chunks) == 15 and len({c['chunk_id'] for c in chunks}) == 15, 'Chunk count or identity mismatch.')
    narratives = []
    for c in chunks:
        require(c['approved_for_local_retrieval'] is True and c['verified_fact'] is False, 'Invalid local permissions.')
        require(all(c.get(k) is False for k in prep.FLAGS if k!='approved_for_local_retrieval'), 'Unexpected restricted permission.')
        require(c['chunk_id'] == prep.canonical_hash({k:v for k,v in c.items() if k!='chunk_id'}), 'Chunk ID mismatch.')
        require(c['characters'] == len(c['text']) and c['text_sha256'] == hashlib.sha256(c['text'].encode()).hexdigest(), 'Chunk text integrity mismatch.')
        if c['chunk_kind'] == 'narrative_passage':
            require(c['retrieval_lane']=='semantic_commentary' and c['allowed_mode']=='attributed_company_commentary_only' and c['evidence_type']=='narrative', 'Invalid narrative lane.')
            require(c['text_sha256']==c['passage_sha256'] and bool(c['text'].strip()), 'Invalid narrative text.')
            narratives.append(c)
        else:
            require(c['chunk_kind']=='structured_financial_record' and c['retrieval_lane']=='exact_financial_lookup' and c['allowed_mode']=='exact_as_reported_lookup_only', 'Invalid financial lane.')
    require(len(narratives)==5 and {c['ticker'] for c in narratives}==approval.COMPANIES, 'Narrative coverage mismatch.')
    return narratives


def offline_model():
    # Set before importing the ML libraries. Download is deliberately a separate command.
    os.environ['HF_HUB_OFFLINE']='1'
    os.environ['TRANSFORMERS_OFFLINE']='1'
    os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer
    from sentence_transformers import SentenceTransformer
    path = Path(snapshot_download(repo_id=MODEL, revision=REVISION, local_files_only=True, allow_patterns=list(FILES)))
    require(path.name==REVISION, 'Unexpected model revision.')
    hashes = {name:prep.file_hash(path/name) for name in FILES}
    tokenizer = AutoTokenizer.from_pretrained(str(path), local_files_only=True, trust_remote_code=False)
    model = SentenceTransformer(str(path), device='cpu', local_files_only=True, trust_remote_code=False, model_kwargs={'use_safetensors':True})
    require(model.get_sentence_embedding_dimension()==DIM, 'Unexpected embedding dimension.')
    require(model.max_seq_length == LIMIT, 'Unexpected model sequence limit.')
    info = {'model_id':MODEL,'revision':REVISION,'dimension':DIM,'max_input_tokens':LIMIT,
            'device':'cpu','normalized':True,'dtype':'float32','similarity':'cosine',
            'document_input':'verbatim_chunk_text_no_prefix','query_prefix':QUERY_PREFIX,
            'model_file_hashes':hashes,'model_files_sha256':prep.canonical_hash(hashes),
            'package_versions':{p:importlib.metadata.version(p) for p in ('sentence-transformers','transformers','torch','numpy','huggingface-hub')}}
    return tokenizer,model,info


def generate(chunks, tokenizer, model, info):
    import numpy as np
    narratives=select_narratives(chunks)
    texts=[c['text'] for c in narratives]
    lengths=[len(tokenizer(t, add_special_tokens=True, truncation=False)['input_ids']) for t in texts]
    require(all(0<n<=LIMIT for n in lengths), 'Passage exceeds token limit; stop without truncation.')
    require(info['model_id']==MODEL and info['revision']==REVISION and info['dimension']==DIM and info['max_input_tokens']==LIMIT, 'Unexpected model metadata.')
    vectors=np.asarray(model.encode(texts, batch_size=5, show_progress_bar=False, convert_to_numpy=True, normalize_embeddings=True, prompt=''),dtype=np.float32)
    require(vectors.shape==(5,DIM), 'Unexpected embedding matrix shape.')
    require(bool(np.isfinite(vectors).all()), 'Nonfinite vector value.')
    norms=np.linalg.norm(vectors,axis=1)
    require(bool(np.allclose(norms,1.0,atol=1e-5,rtol=0)), 'Embedding not unit-normalized.')
    model_digest=prep.canonical_hash(info)
    rows=[]
    for c,n,v in zip(narratives,lengths,vectors):
        row={k:c[k] for k in ('chunk_id','evidence_id','ticker','financial_year','topic','category','basis','source_path','source_sha256','locator','text_sha256','passage_sha256','manifest_sha256','candidate_sha256','decision_sha256','retrieval_lane','allowed_mode','approved_for_local_retrieval','verified_fact')}
        row.update({k:c[k] for k in prep.FLAGS})
        row.update(version='mvp-local-embedding-v1', model_id=MODEL,model_revision=REVISION,model_metadata_sha256=model_digest,token_count=n,dimension=DIM,vector=v.tolist())
        row['embedding_id']=prep.canonical_hash(row)
        rows.append(row)
    summary={'version':'mvp-local-embedding-summary-v1','chunks_sha256':CHUNKS_DIGEST,'manifest_sha256':chunking.MANIFEST_DIGEST,
             'packet_sha256':approval.PACKET_DIGEST,'model_id':MODEL,'model_revision':REVISION,'model_metadata_sha256':model_digest,
             'embedding_dimensions':DIM,'max_model_tokens':LIMIT,'max_input_tokens':max(lengths),'min_input_tokens':min(lengths),
             'tokens_by_company':{c['ticker']:n for c,n in zip(narratives,lengths)},'narrative_chunks_embedded':5,'structured_chunks_not_embedded':10,
             'embeddings_generated':5,'truncated_passages':0,'unit_normalized_vectors':5,'embedding_rows_sha256':prep.canonical_hash(rows),
             'approved_for_local_retrieval':15,'unreviewed_excluded':236,'held_excluded':45,'source_files_hash_checked':75,
             'approved_for_ingestion':0,'verified_facts':0,'calculation_allowed':0,'cross_period_calculation_allowed':0,'cross_company_comparison_allowed':0,
             'cloud_ingestion_allowed':False,'independent_human_review':False,'vector_records_written':0,'network_calls':0}
    return rows,summary


def build(root):
    out=root/OUTPUT
    review=root/dashboard.OUTPUT
    require(review.is_dir(),'Dashboard review directory missing.')
    with (review/'.review.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        require(not out.exists(),'Embedding output already exists; preserve the existing run.')
        chunks=load_chunks(root)
        tokenizer,model,info=offline_model()
        rows,summary=generate(chunks,tokenizer,model,info)
        temp=Path(tempfile.mkdtemp(prefix='.embeddings-',dir=out.parent))
        try:
            dashboard.atomic_json(temp/'embeddings.json',rows)
            dashboard.atomic_json(temp/'model_metadata.json',info)
            dashboard.atomic_json(temp/'summary.json',summary)
            temp.rename(out)
        finally:
            if temp.exists(): shutil.rmtree(temp)
    return summary


def block_network(event,args):
    # Python-level outbound networking guard for this CLI process, not an OS sandbox.
    if event in ('socket.connect','socket.getaddrinfo','socket.gethostbyname','socket.gethostbyaddr','socket.sendto','socket.sendmsg'):
        raise RuntimeError('Network access blocked during local embedding generation.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local-use-confirmed',action='store_true')
    args=p.parse_args()
    if not args.local_use_confirmed: p.error('Local use confirmation is required.')
    sys.addaudithook(block_network)
    try:
        print(json.dumps(build(Path.cwd().resolve()),indent=2))
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, ImportError) as exc:
        p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__': main()
