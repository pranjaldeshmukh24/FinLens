"""Step 36C.2: local extractive serving baseline, no generation model calls."""
import argparse
from collections import Counter
from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
import shutil
from statistics import median
import sys
import tempfile
import time
try:
    from . import answer_local_query as v1
except ImportError:
    import answer_local_query as v1

prep, ret = v1.prep, v1.ret
require = prep.require
OUTPUT = prep.OUTPUT / 'local_answer_extractive_v2'
V1_RESULTS = 'dc0c41fa0001b0e30ac87b9c77caec1dfa6db3b6563fcef4a446e7a43dfc2a91'
V1_GENERATOR = 'b46bd525ce86025001640035d674f4f3c0f76d0142191ab60dd0d7e254e13897'
V1_CODE = 'f1808321239a980242cb6e6af01159a7cfb1f638adebe22d239f36eae458d0d6'


def answer(question, db, encode):
    # Reuse V1's permission checks, routing, retrieval, span validation and citation builder.
    # The callback serializes only already validated spans; it performs no inference.
    calls = 0
    def serialize(_question, spans):
        nonlocal calls
        calls += 1
        return json.dumps(spans, ensure_ascii=False)
    result = v1.answer(question, db, encode, serialize)
    if calls:
        require(calls == 1 and result['status'] == 'answer_with_attribution' and
                result['generation_mode'] == 'llm_exact_extract_accepted',
                'Unexpected extractive adapter behavior.')
        result = {**result, 'llm_called': False, 'generation_mode': 'deterministic_extractive'}
    else:
        require(result['llm_called'] is False, 'Unexpected LLM marker.')
    return result


def load_baseline(root, cases):
    require(prep.file_hash(root/'src/answer_local_query.py') == V1_CODE, 'V1 answer implementation changed.')
    old, summary, meta = (prep.read_json(root/v1.OUTPUT/n) for n in ('case_results.json','summary.json','model_metadata.json'))
    require(prep.canonical_hash(old) == summary['results_sha256'] == V1_RESULTS, 'V1 results changed.')
    require(prep.canonical_hash(meta) == summary['generator_metadata_sha256'] == V1_GENERATOR, 'V1 generator metadata changed.')
    require(summary['freeze_sha256']==v1.held.FREEZE_DIGEST and summary['original_holdout_results_sha256']==v1.suff.OLD_HOLDOUT and summary['database_sha256']==v1.suff.gold.DB_DIGEST and summary['sufficiency_replay_sha256']==v1.REPLAY_DIGEST, 'V1 lineage mismatch.')
    require(summary['llm_calls']==6 and summary['llm_exact_extract_accepted']==0 and summary['deterministic_fallbacks']==6 and summary['passed']==30 and summary['holdout_cases_executed']==0, 'Unexpected baseline metrics.')
    require(len(old)==len(cases)==30 and [r['case_id'] for r in old]==[c['case_id'] for c in cases], 'V1 case alignment mismatch.')
    return old


@contextmanager
def runtime(root):
    chunks,vectors,info,cases,path = v1.verify_lineage(root)
    old = load_baseline(root,cases)
    with closing(ret.read_db(path)) as db:
        ret.verify_db(db,chunks,vectors)
        tok,model,actual=ret.emb.offline_model()
        require(ret.emb.approval.same(actual,info),'Embedding model/runtime metadata mismatch.')
        yield db,lambda q:ret.encode_query(q,tok,model),cases,old


def equivalent(a,b):
    excluded={'llm_called','generation_mode'}
    return {k:v for k,v in a.items() if k not in excluded} == {k:v for k,v in b.items() if k not in excluded}


def evaluate(cases,db,encode,old):
    require(all(c['split']=='development' for c in cases),'Development only; no holdout execution.')
    require([c['case_id'] for c in cases]==[r['case_id'] for r in old], 'Case alignment mismatch.')
    rows=[]
    for c,prev in zip(cases,old):
        start=time.perf_counter(); result=answer(c['question'],db,encode); elapsed=(time.perf_counter()-start)*1000
        rows.append({'case_id':c['case_id'],'expected_outcome':c['expected_outcome'],'result':result,'passed':v1.score_case(c,result),'same_answer_and_evidence_as_v1':equivalent(result,prev['result']),'latency_ms':elapsed,'v1_latency_ms':prev['latency_ms']})
    return rows


def summarize(rows):
    narrative=[r for r in rows if r['expected_outcome']=='answer_with_attribution']
    require(bool(narrative),'No answerable narrative cases.')
    before=median(r['v1_latency_ms'] for r in narrative); after=median(r['latency_ms'] for r in narrative)
    return {'version':'mvp-local-extractive-development-v2','development_cases':len(rows),'passed':sum(r['passed'] for r in rows),'failed_case_ids':[r['case_id'] for r in rows if not r['passed']], 'same_answer_and_evidence_as_v1':sum(r['same_answer_and_evidence_as_v1'] for r in rows),'changed_case_ids':[r['case_id'] for r in rows if not r['same_answer_and_evidence_as_v1']], 'by_status':dict(Counter(r['result']['status'] for r in rows)), 'by_generation_mode':dict(Counter(r['result']['generation_mode'] for r in rows)), 'llm_calls':sum(r['result']['llm_called'] for r in rows),'generation_model_loaded':False,'embedding_model_loaded':True,'v1_llm_calls':6,'narrative_answerable_latency_p50_ms':{'v1':before,'v2':after},'latency_excludes_model_loading':True,'latency_comparison_separate_runs_not_controlled_benchmark':True,'holdout_cases_executed':0,'fresh_holdout_cases':0,'independent_gold_labels':0,'production_validated':False,'free_form_generation_enabled':False,'frozen_threshold':v1.freeze.THRESHOLD,'threshold_changed':False,'freeze_sha256':v1.held.FREEZE_DIGEST,'original_holdout_results_sha256':v1.suff.OLD_HOLDOUT,'v1_results_sha256':V1_RESULTS,'v1_generator_metadata_sha256':V1_GENERATOR,'v1_answer_code_sha256':V1_CODE,'results_sha256':prep.canonical_hash(rows),'approved_for_local_retrieval':15,'approved_for_ingestion':0,'verified_facts':0,'calculation_allowed':0,'cloud_ingestion_allowed':False,'network_calls':0}


def build(root):
    out=root/OUTPUT; require(not out.exists(),'Output already exists; preserve the first optimized run.')
    with runtime(root) as (db,encode,cases,old): rows=evaluate(cases,db,encode,old)
    require(len(rows)==30,'Expected 30 development cases.')
    summary=summarize(rows)
    temp=Path(tempfile.mkdtemp(prefix='.extractive-',dir=out.parent))
    try:
        for name,obj in [('case_results.json',rows),('summary.json',summary)]: ret.emb.dashboard.atomic_json(temp/name,obj)
        temp.rename(out)
    finally:
        if temp.exists(): shutil.rmtree(temp)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--local-use-confirmed',action='store_true')
    sub=p.add_subparsers(dest='command',required=True); sub.add_parser('evaluate'); ask=sub.add_parser('ask'); ask.add_argument('question'); a=p.parse_args()
    if not a.local_use_confirmed: p.error('Confirm local use.')
    try:
        os.environ['HF_HUB_DISABLE_TELEMETRY']='1'; os.environ['HF_HUB_OFFLINE']='1'; os.environ['TRANSFORMERS_OFFLINE']='1'
        sys.addaudithook(ret.emb.block_network)
        root=Path.cwd().resolve()
        if a.command=='evaluate': result=build(root)
        else:
            with runtime(root) as (db,encode,_,__): result=answer(a.question,db,encode)
        print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError) as exc: p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__': main()
