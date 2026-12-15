"""36E.3A: shadow candidate: improved financial planning + local extractive QA.
Never edits serving code or previous results; no fresh blind validation.
"""
import argparse
from collections import Counter
from contextlib import closing
import importlib.metadata
import json
import math
import os
from pathlib import Path
import re
import sys
import time
try:
    from . import experiment_narrative_sufficiency as prior
except ImportError:
    import experiment_narrative_sufficiency as prior

query, fresh, v1, prep, ret = prior.query, prior.fresh, prior.v1, prior.prep, prior.ret
require = prep.require
OUT = prep.OUTPUT / 'reader_candidate_experiment_v1'
PRIOR_RESULTS = '3f5525c457d55b83e30c6a7accd6835e885403f1aa81fcedb8bf9a9381cb6cae'
MODEL = 'deepset/minilm-uncased-squad2'
REVISION = '47059258066c6180ef824fb6076f7e2ef774f607'
FILES = ('config.json','model.safetensors','special_tokens_map.json','tokenizer_config.json','vocab.txt')
MAX_TOKENS = 384
MAX_ANSWER = 96
NULL_MARGIN = 0.0  # best span score minus CLS/CLS score; uncalibrated starting point


def model_path(download=False):
    from huggingface_hub import snapshot_download
    p = Path(snapshot_download(repo_id=MODEL,revision=REVISION,allow_patterns=list(FILES),local_files_only=not download))
    require(p.name==REVISION and all((p/f).is_file() for f in FILES),'Pinned QA model files incomplete.')
    return p


def best_span(starts, ends, offsets, sequence, cls):
    """Best contiguous context-only span versus explicit no-answer token. No truncation."""
    n=len(starts)
    require(n==len(ends)==len(offsets)==len(sequence) and 0<=cls<n and sequence[cls] is None,'Invalid QA input alignment.')
    require(all(math.isfinite(x) for x in list(starts)+list(ends)),'Nonfinite QA logits.')
    null=float(starts[cls]+ends[cls]); best=None
    for i in range(n):
        if sequence[i]!=1 or offsets[i][1]<=offsets[i][0]: continue
        for j in range(i,min(i+MAX_ANSWER,n)):
            if sequence[j]!=1: break
            if offsets[j][1]<=offsets[j][0]: continue
            score=float(starts[i]+ends[j]); a,b=offsets[i][0],offsets[j][1]
            if b>a and (best is None or score>best['span_score']):
                best={'start':a,'end':b,'span_score':score}
    if best is None: return {'start':None,'end':None,'span_score':None,'null_score':null,'margin':None}
    return {**best,'null_score':null,'margin':best['span_score']-null}


def load_reader():
    from transformers import AutoTokenizer, AutoModelForQuestionAnswering
    import torch
    path=model_path()
    tok=AutoTokenizer.from_pretrained(str(path),local_files_only=True,trust_remote_code=False,use_fast=True)
    require(tok.is_fast,'Fast tokenizer required for exact source offsets.')
    model=AutoModelForQuestionAnswering.from_pretrained(str(path),local_files_only=True,trust_remote_code=False,use_safetensors=True)
    model.to(device='cpu',dtype=torch.float32).eval()
    def read(q,text):
        enc=tok(q,text,return_tensors='pt',return_offsets_mapping=True,truncation=False)
        n=enc['input_ids'].shape[-1]
        if n>MAX_TOKENS: return {'error':'token_budget_exceeded','input_tokens':n}
        seq=enc.sequence_ids(0); offsets=enc.pop('offset_mapping')[0].tolist()
        cls=enc['input_ids'][0].tolist().index(tok.cls_token_id)
        with torch.inference_mode(): pred=model(**enc)
        return {**best_span(pred.start_logits[0].tolist(),pred.end_logits[0].tolist(),offsets,seq,cls),'input_tokens':n}
    meta={'model_id':MODEL,'revision':REVISION,'license':'CC BY 4.0','model_file_hashes':{f:prep.file_hash(path/f) for f in FILES},'package_versions':{p:importlib.metadata.version(p) for p in ('transformers','torch','huggingface-hub')},'device':'cpu','dtype':'float32','max_input_tokens':MAX_TOKENS,'max_answer_tokens':MAX_ANSWER,'null_margin':NULL_MARGIN,'margin_calibrated':False,'answer_selection':'best context span then containing source sentence(s)'}
    return read,meta


def financial_rewrite(question):
    """Use explicit anchors, never the expected labels. Reject additional requests.
    Limited English pilot; not a comprehensive semantic or policy verifier.
    """
    q=v1.router.normalize(question)
    if re.search(r'\b(?:usd|dollars?|euros?|gbp|millions?|billions?|lakhs?|crores?|percentage|percent|per share|per cent|owners?|shareholders?|minority|non.controlling|both|either|or|and|explain|why|reason|currency|latest|previous|prior|next|last|before|after|between|each|every|all|along with|how many|in words|round|format|table|chart|forecast)\b|[;$%\n]',q): return None
    a=query.anchors(question)
    if a is None: return None
    tail='as of' if a['duration_months']==0 else 'for the quarter ended'
    verb='were' if a['metric']=='total_assets' else 'was'
    canonical=f"What {verb} {v1.NAMES[a['ticker']]}'s {a['basis']} {a['metric'].replace('_',' ')} {tail} {a['period_end']}?"
    p=v1.router.route(canonical)
    if p['lane']!='financial' or p['retrieval_args']!=a or not v1.strict_financial(canonical,a): return None
    return canonical


def reader_select(question,candidates,read):
    reason,e=prior.gate(question,candidates)
    trace={'gate_reason':reason,'top_score':candidates[0]['cosine_similarity'] if candidates else None,'qa_model_called':False,'qa_latency_ms':0.0,'reader_status':reason,'reader_prediction':None,'selected_spans':[]}
    if e is None: return trace,None
    start=time.perf_counter(); pred=read(question,e['text']); trace.update(qa_model_called=True,qa_latency_ms=(time.perf_counter()-start)*1000,reader_prediction=pred)
    if pred.get('error'): trace['reader_status']=pred['error']; return trace,None
    a,b,m=pred.get('start'),pred.get('end'),pred.get('margin')
    if type(m) not in (int,float) or not math.isfinite(m) or m<=NULL_MARGIN:
        trace['reader_status']='no_answer_or_invalid_margin'; return trace,None
    if type(a) is not int or type(b) is not int or not 0<=a<b<=len(e['text']):
        trace['reader_status']='invalid_source_offsets'; return trace,None
    extract=e['text'][a:b]; trace['raw_extract']=extract
    q=v1.router.normalize(question)
    # Answer-type sanity check, not semantic proof. Reject obvious nonnumeric quantity spans.
    if re.search(r'\b(?:how many|how much|what percentage|what proportion|what percentage rate)\b',q) and not re.search(r'\d|\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|hundred|thousand|million|billion|half|quarter)\b',extract,re.I):
        trace['reader_status']='quantity_without_numeric_extract'; return trace,None
    spans=[s for s in prior.sentences(e['text']) if s['start']<b and s['end']>a]
    if not spans or spans[0]['start']>a or spans[-1]['end']<b:
        trace['reader_status']='unmapped_source_offsets'; return trace,None
    trace.update(reader_status='candidate_selected',selected_spans=spans)
    text=[s['text'] for s in spans]
    result={'status':'answer_with_attribution','reason':'reader_span_candidate_unvalidated','lane':'narrative','answer':f"According to {v1.NAMES[e['ticker']]}’s FY {e['financial_year']} annual report: "+'; '.join('“'+s+'”' for s in text)+'. (Company-reported commentary, not independently verified.)','sources':[fresh.source(e)],'llm_called':False,'generation_mode':'extractive_qa_candidate','chunk_id':e['chunk_id'],'supporting_spans':text}
    return trace,result


def answer(question,db,encode,read):
    base=fresh.app.answer(question,db,encode)
    trace={'path':'existing_baseline','qa_model_called':False,'qa_latency_ms':0.0}
    if base['status']=='clarify':
        rewrite=financial_rewrite(question)
        if rewrite:
            r=fresh.app.answer(rewrite,db,encode)
            return r,{**trace,'path':'normalized_financial','normalized_question':rewrite}
    if base['status']=='insufficient_evidence' and base['lane']=='narrative':
        p=v1.router.route(question); a=p['retrieval_args']
        candidates=ret.narrative(db,encode(question),a['ticker'],a['top_k'],a['year'])['candidates']
        t,r=reader_select(question,candidates,read)
        return (r if r is not None else base),{**trace,'path':'reader_shadow',**t}
    return base,trace


def evaluate(cases,db,encode,read,challenge=True):
    rows=[]
    for c in cases:
        start=time.perf_counter(); r,t=answer(c['question'],db,encode,read); ms=(time.perf_counter()-start)*1000
        scores=fresh.score(c,r) if challenge else {'passed':v1.score_case(c,r)}
        rows.append({'case_id':c['case_id'],'category':c['category'],'expected_outcome':c['expected_outcome'],'result':r,'trace':t,'latency_ms':ms,**scores})
    return rows


def summarize(rows):
    positive=[r for r in rows if r['expected_outcome'] in ('answer_as_reported','answer_with_attribution')]; negative=[r for r in rows if r not in positive]
    return {'cases':len(rows),'passed':sum(r['passed'] for r in rows),'answerable_cases':len(positive),'answerable_passed':sum(r['passed'] for r in positive),'nonanswer_cases':len(negative),'nonanswer_passed':sum(r['passed'] for r in negative),'unexpected_answers':sum(r['result']['status'] in ('answer_as_reported','answer_with_attribution') for r in negative),'failed_case_ids':[r['case_id'] for r in rows if not r['passed']],'by_category':{k:{'cases':sum(r['category']==k for r in rows),'passed':sum(r['category']==k and r['passed'] for r in rows)} for k in sorted({r['category'] for r in rows})},'qa_model_calls':sum(r['trace']['qa_model_called'] for r in rows),'qa_latency_ms_total':sum(r['trace']['qa_latency_ms'] for r in rows)}


def run(root):
    require(not (root/OUT).exists(),'Experiment output already exists; preserve first run.')
    chunks,vectors,info,_,dbpath=v1.verify_lineage(root); fresh.verify_baseline(root)
    cases,cfg=(prep.read_json(root/fresh.DRAFT/n) for n in ('cases.json','config.json'))
    old,s=(prep.read_json(root/fresh.OUTPUT/n) for n in ('case_results.json','summary.json'))
    require(prep.canonical_hash(cases)==query.DATA==s['dataset_sha256'] and prep.canonical_hash(cfg)==query.CONFIG==s['config_sha256'] and prep.canonical_hash(old)==query.RESULTS==s['results_sha256'],'Challenge lineage mismatch.')
    require(s['owner_review_attested_labels']==30 and len(cases)==len(old)==30,'Challenge review mismatch.')
    for path,digest in cfg['code_hashes'].items(): require(prep.file_hash(root/path)==digest,'Existing challenge code changed: '+path)
    qr,qs=(prep.read_json(root/query.OUT/n) for n in ('case_results.json','summary.json'))
    require(prep.canonical_hash(qr)==qs['results_sha256']==prior.QUERY_RESULTS,'Financial experiment changed.')
    nr,ns=(prep.read_json(root/prior.OUT/n) for n in ('case_results.json','summary.json'))
    require(prep.canonical_hash(nr)==ns['results_sha256']==PRIOR_RESULTS,'Narrative experiment changed.')
    hist=prep.read_json(root/v1.suff.gold.OUTPUT/'eval_cases.json')
    require(prep.canonical_hash(hist)==v1.suff.dev.DATASET_DIGEST and len(hist)==50,'Historical dataset changed.')
    read,meta=load_reader()
    with closing(ret.read_db(dbpath)) as db:
        ret.verify_db(db,chunks,vectors)
        tok,model,actual=ret.emb.offline_model()
        require(ret.emb.approval.same(actual,info),'Embedding model/runtime metadata mismatch.')
        encode=lambda q:ret.encode_query(q,tok,model)
        challenge=evaluate(cases,db,encode,read)
        development=evaluate([c for c in hist if c['split']=='development'],db,encode,read,False)
        historical=evaluate([c for c in hist if c['split']=='holdout'],db,encode,read,False)
    require(len(challenge)==30 and len(development)==30 and len(historical)==20,'Unexpected eval counts.')
    cs,ds,hs=map(summarize,(challenge,development,historical))
    summary={'version':'mvp-reader-candidate-experiment-v1','challenge_regression':cs,'development_regression':ds,'historical_holdout_regression':hs,'proposed_regression_gate_passed':cs['passed']>=27 and cs['answerable_passed']>=17 and cs['unexpected_answers']==0 and cs['nonanswer_passed']==10 and ds['passed']==30 and hs['passed']==20,'serving_modified':False,'fresh_holdout_cases':0,'independent_gold_labels':0,'production_validated':False,'free_form_generation_enabled':False,'llm_calls':0,'qa_model_calls':sum(x['qa_model_calls'] for x in (cs,ds,hs)),'network_calls':0,'frozen_threshold':v1.freeze.THRESHOLD,'threshold_changed':False,'qa_null_margin':NULL_MARGIN,'qa_margin_calibrated':False,'dataset_sha256':query.DATA,'original_challenge_results_sha256':query.RESULTS,'prior_narrative_results_sha256':PRIOR_RESULTS,'model_metadata_sha256':prep.canonical_hash(meta),'results_sha256':prep.canonical_hash(challenge),'development_results_sha256':prep.canonical_hash(development),'historical_results_sha256':prep.canonical_hash(historical)}
    fresh.write_dir(root/OUT,{'case_results.json':challenge,'development_results.json':development,'historical_results.json':historical,'model_metadata.json':meta,'summary.json':summary})
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--local-use-confirmed',action='store_true'); p.add_argument('command',choices=('download-model','evaluate')); a=p.parse_args()
    if not a.local_use_confirmed: p.error('Confirm local use.')
    try:
        os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
        if a.command=='download-model': print(model_path(True)); return
        os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1'); sys.addaudithook(ret.emb.block_network)
        print(json.dumps(run(Path.cwd().resolve()),indent=2,ensure_ascii=False,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError) as exc: p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__': main()
