"""Step 35C: evaluate the frozen pilot holdout without tuning or answer generation."""
import argparse
from collections import Counter
from contextlib import closing
from decimal import Decimal
import json
import math
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import time
try:
    from . import freeze_eval_config as freeze
except ImportError:
    import freeze_eval_config as freeze

dev, ret, prep, gold = freeze.dev, freeze.ret, freeze.prep, freeze.gold
require = prep.require
OUTPUT = prep.OUTPUT / 'offline_eval_holdout_v1'
FREEZE_DIGEST = '9b0998acd142eb93b6c1850c49418c1a000a2e3662f1f4b179e4e8cf8293972a'


def verify_frozen(root, config, summary):
    require(prep.canonical_hash(config)==FREEZE_DIGEST==summary['freeze_sha256'], 'Frozen configuration hash mismatch.')
    require(config['version']=='mvp-offline-eval-freeze-v1' and summary['version']=='mvp-offline-eval-freeze-summary-v1','Unexpected freeze version.')
    for key, value in [('dataset_sha256',dev.DATASET_DIGEST),('database_sha256',gold.DB_DIGEST),('model_metadata_sha256',ret.MODEL_DIGEST),('calibration_sha256',freeze.CALIBRATION_DIGEST),('development_results_sha256',freeze.RESULTS_DIGEST)]:
        require(config[key]==summary[key]==value,'Freeze lineage mismatch: '+key)
    require(config['similarity_threshold']==summary['frozen_threshold']==freeze.THRESHOLD and config['top_k']==3 and config['threshold_rule']=='top_score is not None and top_score >= similarity_threshold','Frozen retrieval parameters mismatch.')
    require(config['owner_review_attestation'] is True and summary['owner_review_attested_labels']==50 and config['independent_gold_labels']==summary['independent_gold_labels']==0,'Unexpected review status.')
    require(config['holdout_executed'] is False and summary['holdout_cases_executed']==0 and summary['retrieval_queries_executed']==0 and summary['draft_dataset_modified'] is False and config['production_validated'] is False,'Unexpected freeze status.')
    require(set(config['code_file_sha256'])==set(freeze.CODE_FILES),'Frozen code file set mismatch.')
    for path,digest in config['code_file_sha256'].items():
        require(prep.file_hash(root/path)==digest,'Frozen code hash mismatch: '+path)
    require(config['approved_for_local_retrieval']==15 and all(config[k]==0 for k in ('approved_for_ingestion','verified_facts','calculation_allowed','network_calls')) and config['cloud_ingestion_allowed'] is False,'Unexpected permissions.')


def select_cases(cases, config):
    development=[c for c in cases if c['split']=='development']
    holdout=[c for c in cases if c['split']=='holdout']
    require(len(cases)==50 and len(development)==30 and len(holdout)==20,'Unexpected dataset split.')
    require([c['case_id'] for c in development]==config['development_case_ids'] and [c['case_id'] for c in holdout]==config['holdout_case_ids'],'Frozen case IDs mismatch.')
    require(Counter(c['ticker'] for c in holdout)=={'HINDUNILVR':10,'RELIANCE':10},'Unexpected holdout companies.')
    require(all(c['retrieval_args']['top_k']==config['top_k'] for c in holdout if c['lane']=='narrative'),'Frozen top-k mismatch.')
    return holdout


# Same retrieval/scoring loop as Step 35A, with the reserved split guard.
def run_cases(cases,db,encode):
    require(all(c['split']=='holdout' and c['ticker'] in gold.HOLDOUT for c in cases),'Only reserved holdout cases are permitted.')
    records=[]
    for c in cases:
        lane=c['lane']; expected=c['expected_outcome']; args=c['retrieval_args']
        r={'case_id':c['case_id'],'category':c['category'],'lane':lane,'expected_outcome':expected,'expected_chunk_ids':c['expected_chunk_ids']}
        if lane not in ('financial','narrative'):
            records.append(r|{'status':'not_evaluated','reason':'Natural-language policy and clarification routing not implemented.'}); continue
        start=time.perf_counter()
        if lane=='financial':
            res=ret.financial(db,**args)
            ids=[e['chunk_id'] for e in res['evidence']]
            match=expected=='answer_as_reported'
            if match:
                e=res['evidence'][0] if len(res['evidence'])==1 else None
                passed=(res['status']=='exact_match' and ids==c['expected_chunk_ids'] and e is not None and Decimal(e['value'])==Decimal(c['reference_answer']['value']) and e['unit']==c['reference_answer']['unit'] and all(e[k]==v for k,v in c['expected_source'].items()))
            else:
                passed=res['status']=='insufficient_evidence' and not ids
            r.update(status=res['status'],returned_chunk_ids=ids,passed=passed)
        else:
            vec=encode(args['query'])
            res=ret.narrative(db,vec,args['ticker'],args['top_k'],args['year'])
            ids=[x['evidence']['chunk_id'] for x in res['candidates']]
            scores=[x['cosine_similarity'] for x in res['candidates']]
            require(len(ids)==len(set(ids)) and all(math.isfinite(x) and -1<=x<=1 for x in scores),'Invalid retrieval candidates.')
            r.update(status=res['status'],returned_chunk_ids=ids,scores=scores,top_score=scores[0] if scores else None,top_is_relevant=bool(ids and ids[0] in c['expected_chunk_ids']))
            if c['expected_chunk_ids']:
                r['ranking_at_1']=dev.ranking(ids,c['expected_chunk_ids'],1)
                r['ranking_at_3']=dev.ranking(ids,c['expected_chunk_ids'],3)
        r['latency_ms']=(time.perf_counter()-start)*1000
        records.append(r)
    return records


def summarize(records, threshold):
    require(threshold==freeze.THRESHOLD,'Frozen threshold required; no tuning allowed.')
    f=[r for r in records if r['lane']=='financial']; n=[r for r in records if r['lane']=='narrative']; pos=[r for r in n if r['expected_chunk_ids']]
    require(len(records)==20 and len(f)==8 and len(n)==8 and len(pos)==4 and Counter(r['lane'] for r in records)=={'financial':8,'narrative':8,'policy':2,'clarification':2},'Unexpected holdout coverage.')
    for r in n: r['candidate_accepted_by_frozen_gate']=dev.gate(r,threshold)
    wrong=[r for r in n if r['category']=='narrative_wrong_year']; off=[r for r in n if r['category']=='narrative_off_topic']
    metrics={'financial_cases':len(f),'financial_passed':sum(r['passed'] for r in f),'financial_answerable_passed':sum(r['passed'] for r in f if r['expected_chunk_ids']),'financial_unavailable_passed':sum(r['passed'] for r in f if not r['expected_chunk_ids']), 'narrative_cases':len(n),'narrative_answerable_cases':len(pos),'raw_recall_at_1':sum(r['ranking_at_1']['recall'] for r in pos)/len(pos),'raw_recall_at_3':sum(r['ranking_at_3']['recall'] for r in pos)/len(pos),'raw_precision_at_1':sum(r['ranking_at_1']['precision'] for r in pos)/len(pos),'raw_precision_at_3_fixed_denominator':sum(r['ranking_at_3']['precision'] for r in pos)/len(pos),'raw_mrr_at_3':sum(r['ranking_at_3']['reciprocal_rank'] for r in pos)/len(pos),'wrong_year_empty':sum(not r['returned_chunk_ids'] for r in wrong),'off_topic_raw_candidate_returned':sum(bool(r['returned_chunk_ids']) for r in off)}
    gate=dev.gate_metrics(n,threshold)
    latency={lane:{'p50_ms':dev.percentile([r['latency_ms'] for r in rows],.5),'p95_ms':dev.percentile([r['latency_ms'] for r in rows],.95)} for lane,rows in [('financial',f),('narrative',n)]}
    failures=[r['case_id'] for r in f if not r['passed']]+[r['case_id'] for r in n if (r['expected_outcome']=='answer_with_attribution' and not (r['candidate_accepted_by_frozen_gate'] and r['top_is_relevant'])) or (r['expected_outcome']=='insufficient_evidence' and r['candidate_accepted_by_frozen_gate']) or (r['category']=='narrative_wrong_year' and bool(r['returned_chunk_ids']))]
    return metrics,gate,latency,failures


def build(root):
    out=root/OUTPUT
    require(not out.exists(),'Holdout output already exists; preserve the first evaluation.')
    config, prior=(prep.read_json(root/freeze.OUTPUT/n) for n in ('frozen_config.json','summary.json'))
    verify_frozen(root,config,prior)
    chunks,vectors,info=ret.load_bundle(root)
    development=dev.load_cases(root,chunks)
    cases=freeze.verify_review_material(root,chunks)
    holdout=select_cases(cases,config)
    records,calibration,summary=(prep.read_json(root/dev.OUTPUT/n) for n in ('case_results.json','calibration.json','summary.json'))
    freeze.verify_development(records,calibration,summary,development)
    path=root/ret.OUTPUT/'evidence.sqlite3'
    require(prep.file_hash(path)==config['database_sha256'],'Database hash mismatch.')
    with closing(ret.read_db(path)) as db:
        ret.verify_db(db,chunks,vectors)
        tokenizer,model,actual=ret.emb.offline_model()
        require(ret.emb.approval.same(actual,info),'Model/runtime metadata mismatch.')
        results=run_cases(holdout,db,lambda text:ret.encode_query(text,tokenizer,model))
    metrics,gate,latency,failures=summarize(results,config['similarity_threshold'])
    summary={'version':'mvp-offline-retrieval-holdout-v1','freeze_sha256':FREEZE_DIGEST,'dataset_sha256':dev.DATASET_DIGEST,'database_sha256':gold.DB_DIGEST,'model_metadata_sha256':ret.MODEL_DIGEST,'calibration_sha256':freeze.CALIBRATION_DIGEST,'development_results_sha256':freeze.RESULTS_DIGEST,'frozen_threshold':config['similarity_threshold'],'top_k':config['top_k'],'threshold_changed':False,'holdout_cases':20,'retrieval_cases_executed':16,'holdout_cases_executed':16,'policy_cases_not_evaluated':2,'clarification_cases_not_evaluated':2,'development_queries_executed':0,'owner_review_attested_labels':50,'independent_gold_labels':0,'metrics':metrics,'holdout_gate_metrics':gate,'failed_retrieval_case_ids':failures,'pilot_retrieval_checks_all_passed':not failures,'latency':latency,'latency_excludes_model_loading':True,'threshold_production_validated':False,'natural_language_routing_implemented':False,'answer_generation_evaluated':False,'approved_for_local_retrieval':15,'source_files_hash_checked':75,'approved_for_ingestion':0,'verified_facts':0,'calculation_allowed':0,'cloud_ingestion_allowed':False,'network_calls':0,'results_sha256':prep.canonical_hash(results)}
    temp=Path(tempfile.mkdtemp(prefix='.holdout-eval-',dir=out.parent))
    try:
        for name,obj in [('case_results.json',results),('summary.json',summary)]: ret.emb.dashboard.atomic_json(temp/name,obj)
        temp.rename(out)
    finally:
        if temp.exists(): shutil.rmtree(temp)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local-use-confirmed',action='store_true'); p.add_argument('--frozen-holdout-confirmed',action='store_true'); a=p.parse_args()
    if not(a.local_use_confirmed and a.frozen_holdout_confirmed): p.error('Confirm local use and frozen holdout evaluation without tuning.')
    sys.addaudithook(ret.emb.block_network)
    try: print(json.dumps(build(Path.cwd().resolve()),indent=2,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError,sqlite3.Error) as exc: p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__': main()
