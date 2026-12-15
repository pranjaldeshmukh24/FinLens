"""Step 35A: draft development-only retrieval diagnostics; no answers or holdout runs."""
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
    from . import build_golden_eval_dataset as gold
except ImportError:
    import build_golden_eval_dataset as gold
ret=gold.ret
prep=ret.prep
require=prep.require
OUTPUT=prep.OUTPUT/'offline_eval_development_v1'
DATASET_DIGEST='b6587a09cfbd8d0bc09abd22e1a7bc9249c4620a57d36d3862a0454f2e452b0a'


def load_cases(root,chunks):
    folder=root/gold.OUTPUT
    cases=prep.read_json(folder/'eval_cases.json')
    summary=prep.read_json(folder/'summary.json')
    require(prep.canonical_hash(cases)==DATASET_DIGEST==summary['dataset_sha256'],'Dataset hash mismatch.')
    require(ret.emb.approval.same(cases,gold.make_cases(chunks)), 'Dataset differs from authorized draft.')
    require(summary['version']==gold.VERSION and summary['labels_pending_owner_review']==50 and summary['independent_gold_labels']==0 and summary['database_sha256']==gold.DB_DIGEST and summary['chunks_sha256']==ret.emb.CHUNKS_DIGEST,'Unexpected evaluation lineage or label status.')
    require((Counter(c['split'] for c in cases))=={'development':30,'holdout':20},'Unexpected split.')
    return [c for c in cases if c['split']=='development']


def ranking(ids, relevant, k):
    require(k>0 and bool(relevant),'Ranking metric requires positive K and relevant IDs.')
    found=set(ids[:k]) & set(relevant)
    return {'recall':len(found)/len(set(relevant)), 'precision':len(found)/k,
            'reciprocal_rank':next((1/(i+1) for i,x in enumerate(ids[:k]) if x in relevant),0.)}


def run_cases(cases,db,encode):
    require(all(c['split']=='development' for c in cases),'Holdout execution forbidden in Step 35A.')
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
                r['ranking_at_1']=ranking(ids,c['expected_chunk_ids'],1)
                r['ranking_at_3']=ranking(ids,c['expected_chunk_ids'],3)
        r['latency_ms']=(time.perf_counter()-start)*1000
        records.append(r)
    return records


def gate(r,threshold):
    return r['top_score'] is not None and r['top_score']>=threshold


def gate_metrics(rows,threshold):
    positives=[r for r in rows if r['expected_outcome']=='answer_with_attribution']
    negatives=[r for r in rows if r['expected_outcome']=='insufficient_evidence']
    require(positives and negatives,'Both positive and negative narrative cases required.')
    tp=sum(gate(r,threshold) and r['top_is_relevant'] for r in positives)
    # Wrong candidate acceptance is a failure even on answerable cases.
    wrong_positive=sum(gate(r,threshold) and not r['top_is_relevant'] for r in positives)
    fp=sum(gate(r,threshold) for r in negatives)
    tn=len(negatives)-fp
    return {'relevant_accepted':tp,'answerable_not_correctly_accepted':len(positives)-tp,'wrong_candidate_accepted_on_answerable':wrong_positive,'negative_accepted':fp,'negative_rejected':tn,'answerable_acceptance_recall':tp/len(positives),'negative_rejection_rate':tn/len(negatives),'candidate_gate_accuracy':(tp+tn)/len(rows)}


def calibrate(rows):
    # Safety-first: minimize false acceptance, maximize relevant acceptance,
    # then use the most conservative threshold among equivalent observed gates.
    scores=sorted({r['top_score'] for r in rows if r['top_score'] is not None})
    require(scores,'No candidate scores available for development calibration.')
    thresholds=[-1.0,*scores,math.nextafter(scores[-1],math.inf)]
    trials=[{'threshold':t,**gate_metrics(rows,t)} for t in sorted(set(thresholds))]
    best=min(trials,key=lambda x:(x['negative_accepted']+x['wrong_candidate_accepted_on_answerable'],-x['relevant_accepted'],-x['threshold']))
    return {'selection_rule':'minimize wrong acceptances, then maximize relevant accepts, then prefer higher threshold','provisional_threshold':best['threshold'],'development_metrics':{k:v for k,v in best.items() if k!='threshold'},'trials':trials,'production_validated':False,'holdout_evaluated':False}


def percentile(values,p):
    require(bool(values) and 0<=p<=1,'Invalid percentile inputs.')
    v=sorted(values); x=(len(v)-1)*p; lo=math.floor(x); hi=math.ceil(x)
    return v[lo]+(x-lo)*(v[hi]-v[lo])


def summarize(records):
    f=[r for r in records if r['lane']=='financial']; n=[r for r in records if r['lane']=='narrative']; pos=[r for r in n if r['expected_chunk_ids']]
    require(len(records)==30 and len(f)==12 and len(n)==12 and len(pos)==6,'Unexpected development coverage.')
    config=calibrate(n); threshold=config['provisional_threshold']
    for r in n: r['candidate_accepted_by_provisional_gate']=gate(r,threshold)
    wrong=[r for r in n if r['category']=='narrative_wrong_year']; off=[r for r in n if r['category']=='narrative_off_topic']
    metrics={'financial_cases':len(f),'financial_passed':sum(r['passed'] for r in f),'financial_answerable_passed':sum(r['passed'] for r in f if r['expected_chunk_ids']),'financial_unavailable_passed':sum(r['passed'] for r in f if not r['expected_chunk_ids']), 'narrative_cases':len(n),'narrative_answerable_cases':len(pos),'raw_recall_at_1':sum(r['ranking_at_1']['recall'] for r in pos)/len(pos),'raw_recall_at_3':sum(r['ranking_at_3']['recall'] for r in pos)/len(pos),'raw_precision_at_1':sum(r['ranking_at_1']['precision'] for r in pos)/len(pos),'raw_precision_at_3_fixed_denominator':sum(r['ranking_at_3']['precision'] for r in pos)/len(pos),'raw_mrr_at_3':sum(r['ranking_at_3']['reciprocal_rank'] for r in pos)/len(pos),'wrong_year_empty':sum(not r['returned_chunk_ids'] for r in wrong),'off_topic_raw_candidate_returned':sum(bool(r['returned_chunk_ids']) for r in off)}
    latency={lane:{'p50_ms':percentile([r['latency_ms'] for r in rows],.5),'p95_ms':percentile([r['latency_ms'] for r in rows],.95)} for lane,rows in [('financial',f),('narrative',n)]}
    return metrics,config,latency


def build(root):
    out=root/OUTPUT
    require(not out.exists(),'Development evaluation output already exists; preserve the run.')
    chunks,rows,info=ret.load_bundle(root)
    cases=load_cases(root,chunks)
    path=root/ret.OUTPUT/'evidence.sqlite3'
    prior=prep.read_json(root/ret.OUTPUT/'summary.json')
    require(prep.file_hash(path)==gold.DB_DIGEST==prior['database_sha256'],'Database hash mismatch.')
    with closing(ret.read_db(path)) as db:
        ret.verify_db(db,chunks,rows)
        tokenizer,model,actual=ret.emb.offline_model()
        require(ret.emb.approval.same(actual,info),'Model/runtime metadata mismatch.')
        records=run_cases(cases,db,lambda text:ret.encode_query(text,tokenizer,model))
    metrics,config,latency=summarize(records)
    config.update(dataset_sha256=DATASET_DIGEST,database_sha256=gold.DB_DIGEST,model_metadata_sha256=ret.MODEL_DIGEST,split='development',label_review_status='pending_owner_review')
    summary={'version':'mvp-offline-retrieval-development-v1','dataset_sha256':DATASET_DIGEST,'database_sha256':gold.DB_DIGEST,'model_metadata_sha256':ret.MODEL_DIGEST,'development_cases':30,'retrieval_cases_executed':24,'holdout_cases_executed':0,'policy_cases_not_evaluated':3,'clarification_cases_not_evaluated':3,'labels_pending_owner_review':50,'independent_gold_labels':0,'metrics':metrics,'provisional_threshold':config['provisional_threshold'],'development_gate_metrics':config['development_metrics'],'latency':latency,'latency_excludes_model_loading':True,'threshold_production_validated':False,'natural_language_routing_implemented':False,'answer_generation_evaluated':False,'approved_for_local_retrieval':15,'source_files_hash_checked':75,'approved_for_ingestion':0,'verified_facts':0,'calculation_allowed':0,'cloud_ingestion_allowed':False,'network_calls':0,'results_sha256':prep.canonical_hash(records),'calibration_sha256':prep.canonical_hash(config)}
    temp=Path(tempfile.mkdtemp(prefix='.offline-eval-',dir=out.parent))
    try:
        for name,obj in [('case_results.json',records),('calibration.json',config),('summary.json',summary)]: ret.emb.dashboard.atomic_json(temp/name,obj)
        temp.rename(out)
    finally:
        if temp.exists(): shutil.rmtree(temp)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--local-use-confirmed',action='store_true'); p.add_argument('--draft-development-confirmed',action='store_true'); a=p.parse_args()
    if not(a.local_use_confirmed and a.draft_development_confirmed): p.error('Confirm local use and draft development-only evaluation.')
    sys.addaudithook(ret.emb.block_network)
    try: print(json.dumps(build(Path.cwd().resolve()),indent=2,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError,sqlite3.Error) as exc: p.exit(1,f'STOP: {exc}\n')
if __name__=='__main__': main()
