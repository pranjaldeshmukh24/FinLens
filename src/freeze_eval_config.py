"""Step 35B: freeze the owner-reviewed pilot benchmark and development threshold."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
try:
    from . import run_offline_eval as dev
except ImportError:
    import run_offline_eval as dev
ret, prep, gold = dev.ret, dev.prep, dev.gold
require = prep.require
OUTPUT = prep.OUTPUT / 'offline_eval_frozen_v1'
RESULTS_DIGEST = '0ef6afa4b035e271ca98067c28bff30d72414da44c8921b01d410ed84719738f'
CALIBRATION_DIGEST = '76927b886c547a6ff0a54829362d491b2ede8f90792a4916735dbe0a33177ad1'
THRESHOLD = 0.5669185113849664
CODE_FILES = ('src/run_offline_eval.py','src/local_retrieval.py','src/build_local_embeddings.py','src/build_golden_eval_dataset.py')
LIMITATIONS = ['AI-assisted owner review, not independent gold labels.', 'Company-level split with only one narrative passage per company.', 'Repeated templates and CEO compensation negatives; HINDUNILVR-07 has a wording typo.', 'Expected metadata and lanes supplied by the harness; not natural-language routing.', 'Similarity acceptance is not answer entailment; no response generation evaluated.', 'Holdout labels were visible during authoring; holdout not executed or used to tune.']


def verify_development(records, config, summary, development):
    require(prep.canonical_hash(records)==RESULTS_DIGEST==summary['results_sha256'], 'Development result hash mismatch.')
    require(prep.canonical_hash(config)==CALIBRATION_DIGEST==summary['calibration_sha256'], 'Calibration hash mismatch.')
    require(summary['version']=='mvp-offline-retrieval-development-v1' and summary['development_cases']==30 and summary['retrieval_cases_executed']==24 and summary['holdout_cases_executed']==0, 'Unexpected development coverage.')
    for key, value in [('dataset_sha256',dev.DATASET_DIGEST),('database_sha256',gold.DB_DIGEST),('model_metadata_sha256',ret.MODEL_DIGEST)]:
        require(summary[key]==config[key]==value,'Lineage mismatch: '+key)
    require(config['split']=='development' and config['holdout_evaluated'] is False and config['production_validated'] is False and summary['threshold_production_validated'] is False,'Unexpected calibration status.')
    require(summary['labels_pending_owner_review']==50 and summary['independent_gold_labels']==0 and config['label_review_status']=='pending_owner_review','Unexpected review status.')
    require([r['case_id'] for r in records]==[c['case_id'] for c in development],'Development case IDs mismatch.')
    for r,c in zip(records,development):
        require(all(r[k]==c[k] for k in ('category','lane','expected_outcome','expected_chunk_ids')),'Development label mismatch.')
    # Recompute only from stored scores; no embedding inference and no holdout execution.
    metrics, computed, latency = dev.summarize([dict(r) for r in records])
    require(all(config[k]==v for k,v in computed.items()),'Calibration cannot be reproduced from development scores.')
    require(metrics==summary['metrics'] and latency==summary['latency'] and computed['development_metrics']==summary['development_gate_metrics'],'Development metrics mismatch.')
    require(summary['provisional_threshold']==computed['provisional_threshold']==THRESHOLD,'Frozen threshold mismatch.')
    require(metrics['financial_passed']==12 and computed['development_metrics']['relevant_accepted']==6 and computed['development_metrics']['negative_accepted']==0,'Development gate criteria not met.')


def verify_review_material(root,chunks):
    cases=prep.read_json(root/gold.OUTPUT/'eval_cases.json')
    require(len(cases)==50 and all(c['label_review_status']=='pending_owner_review' for c in cases),'Unexpected draft labels.')
    require((root/gold.OUTPUT/'review_labels.md').read_text(encoding='utf-8')==gold.review_text(cases),'Review document differs from dataset.')
    # Strengthen source check of the second HDFC-05 claim without editing the frozen question.
    h=[c for c in chunks if c['ticker']=='HDFCBANK' and c['evidence_type']=='narrative']
    require(len(h)==1 and 'gains or losses on investment operations' in h[0]['text'].casefold(),'HDFC-05 second claim not supported by local passage.')
    return cases


def build(root, owner_review_confirmed=False):
    require(owner_review_confirmed is True,'Owner review of all 50 labels must be explicitly confirmed.')
    out=root/OUTPUT
    require(not out.exists(),'Freeze already exists; preserve the original configuration.')
    chunks,vectors,info=ret.load_bundle(root)
    development=dev.load_cases(root,chunks)
    cases=verify_review_material(root,chunks)
    db_path=root/ret.OUTPUT/'evidence.sqlite3'
    require(prep.file_hash(db_path)==gold.DB_DIGEST,'Database hash mismatch.')
    with closing(ret.read_db(db_path)) as db: ret.verify_db(db,chunks,vectors)
    records,config,summary=(prep.read_json(root/dev.OUTPUT/n) for n in ('case_results.json','calibration.json','summary.json'))
    verify_development(records,config,summary,development)
    code_hashes={p:prep.file_hash(root/p) for p in CODE_FILES}
    frozen={'version':'mvp-offline-eval-freeze-v1','dataset_sha256':dev.DATASET_DIGEST,'database_sha256':gold.DB_DIGEST,'model_metadata_sha256':ret.MODEL_DIGEST,'development_results_sha256':RESULTS_DIGEST,'calibration_sha256':CALIBRATION_DIGEST,'similarity_threshold':THRESHOLD,'threshold_rule':'top_score is not None and top_score >= similarity_threshold','top_k':3,'code_file_sha256':code_hashes,'development_case_ids':[c['case_id'] for c in development],'holdout_case_ids':[c['case_id'] for c in cases if c['split']=='holdout'],'owner_review_attestation':True,'owner_review_scope':'all 50 unchanged draft labels including citations and expected outcomes','independent_gold_labels':0,'holdout_executed':False,'production_validated':False,'natural_language_routing_implemented':False,'answer_generation_evaluated':False,'limitations':LIMITATIONS,'approved_for_local_retrieval':15,'approved_for_ingestion':0,'verified_facts':0,'calculation_allowed':0,'cloud_ingestion_allowed':False,'network_calls':0}
    result={'version':'mvp-offline-eval-freeze-summary-v1','freeze_sha256':prep.canonical_hash(frozen),'dataset_sha256':dev.DATASET_DIGEST,'database_sha256':gold.DB_DIGEST,'model_metadata_sha256':ret.MODEL_DIGEST,'calibration_sha256':CALIBRATION_DIGEST,'development_results_sha256':RESULTS_DIGEST,'frozen_threshold':THRESHOLD,'development_cases':30,'holdout_cases_reserved':20,'owner_review_attested_labels':50,'independent_gold_labels':0,'draft_dataset_modified':False,'holdout_cases_executed':0,'retrieval_queries_executed':0,'source_files_hash_checked':75,'approved_for_local_retrieval':15,'approved_for_ingestion':0,'verified_facts':0,'calculation_allowed':0,'cloud_ingestion_allowed':False,'threshold_production_validated':False,'network_calls':0}
    temp=Path(tempfile.mkdtemp(prefix='.eval-freeze-',dir=out.parent))
    try:
        ret.emb.dashboard.atomic_json(temp/'frozen_config.json',frozen)
        ret.emb.dashboard.atomic_json(temp/'summary.json',result)
        temp.rename(out)
    finally:
        if temp.exists(): shutil.rmtree(temp)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local-use-confirmed',action='store_true')
    p.add_argument('--owner-reviewed-all-50-labels',action='store_true')
    a=p.parse_args()
    if not(a.local_use_confirmed and a.owner_reviewed_all_50_labels): p.error('Confirm local use and personal review of all 50 labels; do not attest if corrections are pending.')
    sys.addaudithook(ret.emb.block_network)
    try: print(json.dumps(build(Path.cwd().resolve(),a.owner_reviewed_all_50_labels),indent=2,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError,sqlite3.Error) as exc: p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__': main()
