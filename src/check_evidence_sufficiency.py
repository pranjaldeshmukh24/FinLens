"""Step 36B: conservative extractive commentary gate; replay frozen retrieval evidence."""
import argparse
from collections import Counter
from contextlib import closing
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile
try:
    from . import run_holdout_eval as held, route_local_query as router
except ImportError:
    import run_holdout_eval as held
    import route_local_query as router

prep, ret, freeze, dev, gold = held.prep, held.ret, held.freeze, held.dev, held.gold
require = prep.require
OUTPUT = prep.OUTPUT / 'evidence_sufficiency_replay_v1'
OLD_HOLDOUT = '1b2a77116bb7b68384943b22bc75537cd0c3a1d3fd54bc6e9c82f81e0ca33959'
ROUTING_DIGEST = '0fc9374193a0643891c14d5d997217748b91c0b7d82ba0a88834dbd7e13def74'
# Explicit narrow query grammar. No case IDs, expected outcomes, answer values or
# reference answers are used to make decisions. Values are matched in the source.
# Full match intentionally abstains on extra requests, unsupported or multi-part intents.
RULES = (
    ('treasury_investments', r'what investment[- ]related activities are included in (?:its|the) treasury segment',
     (r'net interest earnings from the bank[’\']s investment portfolio', r'gains or losses on investment operations')),
    ('treasury_trading', r'does the treasury segment include (?:currency|foreign exchange) and derivatives? trading',
     (r'trading in foreign exchange and derivative contracts',)),
    ('retail_network', r'(?:how extensive is (?:its|the) retail distribution network|how many retail outlets does it reach)',
     (r'(?:over|more than)\s+\d+(?:\.\d+)?\s+million retail outlets across both urban and rural india',)),
    ('household_reach', r'what proportion of indian households does the company say it reaches',
     (r'reaching (?:\w+ out of \w+|\d+(?:\.\d+)?%) indian households',)),
    ('distribution_additions', r'how many sales outlets and service touchpoints did it add',
     (r'adding\s+[\d,]+\s+sales outlets and\s+[\d,]+\s+service touchpoints',)),
    ('retail_format', r'what retail format was introduced to take premium experiences to new locations',
     (r'introduced the [\w -]+? format to bring premium experiences to new geographies',)),
    ('store_brands', r'which store brands does its consumer electronics retailer operate',
     (r'operating [\w -]+? and [\w -]+? stores',)),
    ('after_sales_service', r'what is the name of its in-house after-sales service organi[sz]ation',
     (r'supported by [\w-]+, the in-house after-sales service organi[sz]ation',)),
    ('world_gdp', r'what world gdp growth rate for (20\d{2}) did the annual report cite',
     (r'world gdp grew at a rate of \d+(?:\.\d+)?% in {year}\b',)),
    ('technology_outcomes', r'what outcomes were technology spending decisions tied to',
     (r'technology spending faced sharper scrutiny, with decisions tied to [^.]+\.',)),
)


def check(question, candidates):
    """Returns candidate spans, not generated answers. Caller must supply verified chunks."""
    def no(reason): return {'status':'insufficient_evidence','reason':reason,'chunk_id':None,'supporting_spans':[]}
    plan=router.route(question)
    if plan['lane']!='narrative': return no('not_narrative_route')
    args=plan['retrieval_args']
    if not candidates: return no('no_candidate')
    if len(candidates)>args['top_k']: return no('unexpected_candidate_count')
    # Preserve the frozen V1 top-candidate gate exactly; no fallback or tuning.
    candidate=candidates[0]; score=candidate['cosine_similarity']; e=candidate['evidence']
    if type(score) not in (int,float) or not math.isfinite(score) or not -1<=score<=1: return no('invalid_score')
    if score<freeze.THRESHOLD: return no('below_frozen_threshold')
    if (e.get('ticker')!=args['ticker'] or e.get('financial_year')!=args['year'] or
        e.get('chunk_kind')!='narrative_passage' or e.get('approved_for_local_retrieval') is not True or
        e.get('verified_fact') is not False or e.get('allowed_mode')!='attributed_company_commentary_only' or
        e.get('basis') not in ('company_commentary','segment_commentary','consolidated') or
        not e.get('chunk_id') or not e.get('source_path') or not e.get('source_sha256') or not e.get('locator')):
        return no('metadata_or_permission_mismatch')
    if any(e.get(k) is not False for k in prep.FLAGS if k!='approved_for_local_retrieval'):
        return no('restricted_permission_mismatch')
    # Strictly recognize one question body after the report qualifier.
    q=router.normalize(question).strip()
    m=re.fullmatch(r'according to (.+?)\s+fy\s+20\d{2}[-/]\d{2,4}\s+annual report,\s*(.+?)\?\s*',q)
    if not m or not re.fullmatch(r"(?:"+router.ALIASES[args['ticker']]+r")'s",m[1]): return no('unsupported_question_form')
    for intent,pattern,anchors in RULES:
        match=re.fullmatch(pattern,m[2])
        if not match: continue
        text=e.get('text')
        if not isinstance(text,str) or not text: return no('missing_source_text')
        spans=[]
        for anchor in anchors:
            if '{year}' in anchor: anchor=anchor.format(year=match[1])
            hits=list(re.finditer(anchor,text,re.IGNORECASE))
            if len(hits)!=1: return no('missing_or_ambiguous_source_span')
            h=hits[0]; spans.append({'start':h.start(),'end':h.end(),'text':h.group()})
        # Do not present an arbitrary matched substring as proof of entailment.
        return {'status':'supported_by_pilot_rule','reason':intent,'chunk_id':e['chunk_id'],'supporting_spans':spans,
                'source':{k:e[k] for k in ('source_path','source_sha256','locator')},'allowed_mode':e['allowed_mode']}
    return no('unsupported_question_intent')


def replay(cases,records,chunks):
    require([c['case_id'] for c in cases]==[r['case_id'] for r in records],'Replay case alignment mismatch.')
    index={c['chunk_id']:c for c in chunks}
    rows=[]
    for c,r in zip(cases,records):
        require(all(c[k]==r[k] for k in ('category','lane','expected_outcome','expected_chunk_ids')),'Replay label mismatch.')
        if c['lane']!='narrative': continue
        ids,scores=r['returned_chunk_ids'],r['scores']
        require(len(ids)==len(scores)<=3 and len(set(ids))==len(ids) and all(i in index for i in ids),'Invalid stored candidates.')
        require(r['top_score']==(scores[0] if scores else None),'Stored score mismatch.')
        candidates=[{'evidence':index[i],'cosine_similarity':s} for i,s in zip(ids,scores)]
        result=check(c['question'],candidates)
        accepted=result['status']=='supported_by_pilot_rule'
        positive=c['expected_outcome']=='answer_with_attribution'
        # Expected labels are used ONLY here, after the decision. Verify the labeled
        # supporting phrase occurs in the selected span(s), not merely anywhere in chunk.
        support_ok=bool(accepted and positive and result['chunk_id'] in c['expected_chunk_ids'] and result['source']==c['expected_source'] and
                        any(c['reference_answer']['supporting_phrase'].casefold() in s['text'].casefold() for s in result['supporting_spans']))
        passed=support_ok if positive else not accepted
        rows.append({'case_id':c['case_id'],'split':c['split'],'expected_outcome':c['expected_outcome'],'v1_accepted':dev.gate(r,freeze.THRESHOLD),
                     'accepted_by_rule':accepted,'reference_phrase_and_source_match':support_ok,'passed':passed,'top_score':r['top_score'],'decision':result})
    return rows


def metrics(rows):
    p=[r for r in rows if r['expected_outcome']=='answer_with_attribution']; n=[r for r in rows if r['expected_outcome']=='insufficient_evidence']
    require(p and n,'Both label types required.')
    return {'cases':len(rows),'positive_cases':len(p),'negative_cases':len(n),'relevant_supported':sum(r['passed'] for r in p),
            'negative_accepted':sum(r['accepted_by_rule'] for r in n),'negative_rejected':sum(r['passed'] for r in n),
            'v1_negative_accepted':sum(r['v1_accepted'] for r in n),'passed':sum(r['passed'] for r in rows),'failed_case_ids':[r['case_id'] for r in rows if not r['passed']]}


def build(root):
    out=root/OUTPUT
    require(not out.exists(),'Replay output already exists; preserve the first result.')
    config, prior=(prep.read_json(root/freeze.OUTPUT/n) for n in ('frozen_config.json','summary.json'))
    held.verify_frozen(root,config,prior)
    chunks,vectors,info=ret.load_bundle(root)
    development=dev.load_cases(root,chunks)
    cases=freeze.verify_review_material(root,chunks)
    holdout=held.select_cases(cases,config)
    d,cal,ds=(prep.read_json(root/dev.OUTPUT/n) for n in ('case_results.json','calibration.json','summary.json'))
    freeze.verify_development(d,cal,ds,development)
    h,hs=(prep.read_json(root/held.OUTPUT/n) for n in ('case_results.json','summary.json'))
    require(prep.canonical_hash(h)==hs['results_sha256']==OLD_HOLDOUT,'Original holdout results changed.')
    require(hs['freeze_sha256']==held.FREEZE_DIGEST and hs['threshold_changed'] is False,'Holdout lineage mismatch.')
    rdir=root/prep.OUTPUT/'query_routing_development_v1'
    rr,rs=(prep.read_json(rdir/n) for n in ('case_results.json','summary.json'))
    require(prep.canonical_hash(rr)==rs['results_sha256']==ROUTING_DIGEST and rs['explicit_fields_and_lane_correct']==30,'Routing results mismatch.')
    require(router.evaluate(development)==rr,'Router no longer reproduces recorded development results.')
    db_path=root/ret.OUTPUT/'evidence.sqlite3'
    require(prep.file_hash(db_path)==gold.DB_DIGEST,'Database changed.')
    with closing(ret.read_db(db_path)) as db: ret.verify_db(db,chunks,vectors)
    dr=replay(development,d,chunks); hr=replay(holdout,h,chunks)
    require(len(dr)==12 and len(hr)==8,'Unexpected narrative replay coverage.')
    rows=dr+hr
    summary={'version':'mvp-evidence-sufficiency-replay-v1','development_replay':metrics(dr),'historical_holdout_regression':metrics(hr),
             'frozen_threshold':freeze.THRESHOLD,'threshold_changed':False,'original_holdout_results_sha256':OLD_HOLDOUT,'freeze_sha256':held.FREEZE_DIGEST,
             'dataset_sha256':dev.DATASET_DIGEST,'database_sha256':gold.DB_DIGEST,'routing_results_sha256':ROUTING_DIGEST,
             'results_sha256':prep.canonical_hash(rows),'checker_sha256':prep.file_hash(root/'src/check_evidence_sufficiency.py'),
             'fresh_holdout_cases':0,'retrieval_queries_executed':0,'answers_generated':0,'independent_gold_labels':0,'production_validated':False,
             'rule_based_pilot_only':True,'source_files_hash_checked':75,'approved_for_local_retrieval':15,'approved_for_ingestion':0,'verified_facts':0,'calculation_allowed':0,'cloud_ingestion_allowed':False,'network_calls':0}
    temp=Path(tempfile.mkdtemp(prefix='.sufficiency-',dir=out.parent))
    try:
        for name,obj in [('case_results.json',rows),('summary.json',summary)]: ret.emb.dashboard.atomic_json(temp/name,obj)
        temp.rename(out)
    finally:
        if temp.exists(): shutil.rmtree(temp)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local-use-confirmed',action='store_true')
    p.add_argument('--historical-replay-confirmed',action='store_true')
    a=p.parse_args()
    if not(a.local_use_confirmed and a.historical_replay_confirmed): p.error('Confirm local use and historical replay; not a new holdout.')
    sys.addaudithook(ret.emb.block_network)
    try: print(json.dumps(build(Path.cwd().resolve()),indent=2,ensure_ascii=False,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError) as exc: p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__': main()
