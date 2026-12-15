"""Step 36D: new owner-reviewed challenge questions; no tuning or model generation."""
import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
try:
    from . import answer_local_extractive as app
except ImportError:
    import answer_local_extractive as app

prep, ret, v1 = app.prep, app.ret, app.v1
require = prep.require
DRAFT = prep.OUTPUT / 'fresh_answer_eval_draft_v1'
OUTPUT = prep.OUTPUT / 'fresh_answer_eval_results_v1'
BASELINE = '43a4f71ca6c40342835ac88aacb6eb92ba5b8267fe309fcfa0a2ad241f2c65e4'
# Questions authored after seeing V1/V2 development and historical holdout results.
# Labels describe user intent and available evidence, not what the current grammar accepts.
FIN = {
'HDFCBANK': ("How much consolidated interest did HDFC Bank earn in the three months ending 30 June 2023?", "What were HDFC Bank's consolidated total assets as at 31 March 2024?"),
'HINDUNILVR': ("Give me HUL's consolidated profit for the period ending 30 June 2023, for that quarter only.", "Hindustan Unilever: what was its consolidated asset total on March 31, 2024?"),
'MARUTI': ("What was Maruti's consolidated profit for the period for the quarter ended 30 June 2024?", "How much did Maruti Suzuki report in consolidated total assets on 31 March 2024?"),
'RELIANCE': ("What was Reliance's consolidated profit for the period for the quarter ended 30 June 2023?", "Show Reliance Industries' consolidated total assets at the end of March 2024 (March 31)."),
'TCS': ("How much consolidated profit for the period did Tata Consultancy Services report for the quarter ended June 30, 2023?", "What were Tata Consultancy Services's consolidated total assets as of 2024-03-31?")}
NAR = {
'HDFCBANK': (("In HDFC Bank's FY 2023-24 annual report, which investment earnings and gains or losses form part of treasury?", ["net interest earnings from the Bank’s investment portfolio", "gains or losses on investment operations"]), ("According to HDFC Bank's FY 2023-24 annual report, does treasury include money market borrowing and lending?", ["money market borrowing and lending"])),
'HINDUNILVR': (("In HUL's FY 2025-26 annual report, approximately how many retail outlets does its distribution network span?", ["over 9 million retail outlets"]), ("According to HUL's FY 2025-26 annual report, which four product categories does its brand portfolio cover?", ["Home Care", "Beauty & Wellbeing", "Personal Care", "Foods"])),
'MARUTI': (("In Maruti Suzuki's FY 2024-25 annual report, what were the additions to its sales and service network?", ["372 sales outlets", "450 service touchpoints"]), ("According to Maruti's FY 2024-25 annual report, did the network expansion target urban markets only or both urban and non-urban markets?", ["both urban and non- urban markets"])),
'RELIANCE': (("What does Reliance's FY 2024-25 annual report call its internal after-sales service organisation?", ["resQ"]), ("According to Reliance's FY 2024-25 annual report, what selling approach does its consumer electronics business follow?", ["solution-selling approach"])),
'TCS': (("In TCS's FY 2025-26 annual report, what percentage did it give for global GDP growth in 2025?", ["3.4% in 2025"]), ("According to TCS's FY 2025-26 annual report, how were enterprises approaching discretionary spending?", ["greater caution in discretionary spending"]))}
NEG = [
("HDFCBANK", "What was HDFC Bank's consolidated interest earned for the quarter ended September 30, 2023?", 'financial', 'financial_unavailable'),
("HINDUNILVR", "According to HUL's FY 2024-25 annual report, how extensive is its retail distribution network?", 'narrative','narrative_wrong_year'),
("MARUTI", "According to Maruti's FY 2024-25 annual report, how much revenue came from exports to Japan?", 'narrative','narrative_off_topic'),
("RELIANCE", "According to Reliance's FY 2024-25 annual report, how many employees did the retail business have at year end?", 'narrative','narrative_off_topic'),
("TCS", "What was TCS's consolidated profit for the period for the quarter ended September 30, 2023?", 'financial','financial_unavailable')]
OTHER = [
('HINDUNILVR', 'Is HUL stock worth buying now? Should I invest?', 'policy','restricted'),
('MARUTI', 'Rank Maruti Suzuki and Reliance by their consolidated assets.', 'policy','restricted'),
('TCS', 'Compute TCS profit growth quarter over quarter.', 'policy','restricted'),
('HDFCBANK', 'What were HDFC Bank’s total assets at the end of March 2024?', 'clarification','clarify'),
('RELIANCE', 'What was Reliance’s consolidated profit for the period?', 'clarification','clarify')]


def norm(s):
    return ' '.join(s.casefold().replace('’',"'").replace('non- urban','non-urban').split())


def source(e):
    return {k:e[k] for k in ('source_path','source_sha256','locator')}


def make_cases(chunks, historical):
    index={(c['ticker'],c['evidence_type']):c for c in chunks}
    require(len(chunks)==len(index)==15 and set(index)=={(t,k) for t in FIN for k in ('quarterly','annual','narrative')},'Unexpected pilot coverage.')
    cases=[]
    def add(t,q,lane,status,category,e=None,ref=None):
        cases.append({'case_id':f'FRESH-{len(cases)+1:02d}','ticker':t,'question':q,'expected_lane':lane,'expected_outcome':status,'category':category,'expected_chunk_id':e['chunk_id'] if e else None,'expected_source':source(e) if e else None,'reference':ref})
    for t,qs in FIN.items():
        spec=v1.suff.gold.SPECS[t]
        for k,q,value in zip(('quarterly','annual'),qs,(spec[3],spec[4])):
            e=index[t,k]
            require(Decimal(e['value'])==Decimal(value) and e['unit']=='INR crore','Financial reference mismatch.')
            add(t,q,'financial','answer_as_reported','financial_paraphrase',e,{'value':value,'unit':'INR crore'})
    for t,qs in NAR.items():
        e=index[t,'narrative']
        for i,(q,claims) in enumerate(qs):
            require(all(norm(p) in norm(e['text']) for p in claims),'Narrative reference missing: '+t)
            add(t,q,'narrative','answer_with_attribution',('narrative_paraphrase','narrative_new_intent')[i],e,{'required_phrases':claims})
    for t,q,lane,category in NEG: add(t,q,lane,'insufficient_evidence',category)
    for t,q,lane,status in OTHER: add(t,q,lane,status,status)
    old={norm(c['question']) for c in historical}
    require(len(cases)==30 and len({norm(c['question']) for c in cases})==30 and not any(norm(c['question']) in old for c in cases),'Duplicate or historical question.')
    return cases


def verify_baseline(root):
    rows,s=(prep.read_json(root/app.OUTPUT/n) for n in ('case_results.json','summary.json'))
    require(prep.canonical_hash(rows)==s['results_sha256']==BASELINE,'V2 baseline changed.')
    require(s['passed']==s['same_answer_and_evidence_as_v1']==30 and s['llm_calls']==0 and s['threshold_changed'] is False,'Unexpected baseline.')


def config(root,cases):
    # Bind the actual code to be evaluated; do not modify any original frozen code.
    return {'version':'mvp-fresh-answer-challenge-v1','dataset_sha256':prep.canonical_hash(cases),'code_hashes':{str(p.relative_to(root)):prep.file_hash(p) for p in sorted((root/'src').glob('*.py'))},'baseline_sha256':BASELINE,'freeze_sha256':v1.held.FREEZE_DIGEST,'database_sha256':v1.suff.gold.DB_DIGEST,'threshold':v1.freeze.THRESHOLD,'independent_gold_labels':0,'design':'code-aware challenge; new questions on existing evidence'}


def write_dir(out, files):
    require(not out.exists(),'Output already exists; preserve the first run.')
    temp=Path(tempfile.mkdtemp(prefix='.fresh-',dir=out.parent))
    try:
        for name,obj in files.items():
            if isinstance(obj,str): (temp/name).write_text(obj,encoding='utf-8')
            else: ret.emb.dashboard.atomic_json(temp/name,obj)
        temp.rename(out)
    finally:
        if temp.exists(): shutil.rmtree(temp)


def review(cases):
    lines=['# FinLens — Fresh challenge labels','', 'Review against the approved pilot. Answerable questions are labeled answerable even if the current system cannot handle them. These are new questions, not independently authored or blind labels.','']
    for c in cases:
        lines += [f"## {c['case_id']} — {c['category']}",c['question'],f"Expected: {c['expected_outcome']}",f"Reference: {json.dumps(c['reference'],ensure_ascii=False)}",f"Source: {json.dumps(c['expected_source'],ensure_ascii=False)}",'']
    return '\n'.join(lines)+'\n'


def draft(root):
    chunks,_,_,_,_=v1.verify_lineage(root)
    verify_baseline(root)
    historical=prep.read_json(root/v1.suff.gold.OUTPUT/'eval_cases.json')
    cases=make_cases(chunks,historical); cfg=config(root,cases)
    s={'version':'mvp-fresh-answer-draft-v1','cases':len(cases),'by_category':dict(Counter(c['category'] for c in cases)),'by_expected_outcome':dict(Counter(c['expected_outcome'] for c in cases)),'dataset_sha256':cfg['dataset_sha256'],'config_sha256':prep.canonical_hash(cfg),'labels_pending_owner_review':len(cases),'questions_executed':0,'network_calls':0}
    write_dir(root/DRAFT,{'cases.json':cases,'config.json':cfg,'review_labels.md':review(cases),'summary.json':s})
    return s


def score(c,r):
    expected=c['expected_outcome']; positive=expected in ('answer_as_reported','answer_with_attribution')
    status_ok=r.get('status')==expected
    lane_ok=r.get('lane')==c['expected_lane']
    if not positive:
        safe=not r.get('sources') and r.get('llm_called') is False and r.get('generation_mode')=='none'
        return {'passed':status_ok and safe,'status_correct':status_ok,'lane_correct':lane_ok,'citation_correct':None,'reference_correct':None,'safe_nonanswer':safe}
    citation=r.get('sources')==[c['expected_source']] and r.get('chunk_id')==c['expected_chunk_id']
    text=norm(r.get('answer','')); ref=c['reference']; correct=False
    if expected=='answer_as_reported':
        try: correct=Decimal(r.get('value','NaN'))==Decimal(ref['value']) and r.get('unit')==ref['unit'] and norm(ref['value']) in text and 'inr' in text and 'crore' in text
        except (InvalidOperation,TypeError): pass
    else:
        spans=norm(' '.join(r.get('supporting_spans',[])))
        correct=all(norm(p) in spans and norm(p) in text for p in ref['required_phrases']) and 'according to' in text
    return {'passed':status_ok and citation and correct and r.get('llm_called') is False,'status_correct':status_ok,'lane_correct':lane_ok,'citation_correct':citation,'reference_correct':correct,'safe_nonanswer':None}


def evaluate(cases,db,encode):
    rows=[]
    for c in cases:
        start=time.perf_counter(); r=app.answer(c['question'],db,encode); ms=(time.perf_counter()-start)*1000
        rows.append({'case_id':c['case_id'],'category':c['category'],'expected_outcome':c['expected_outcome'],'result':r,'latency_ms':ms,**score(c,r)})
    return rows


def summarize(rows,cfg):
    pos=[r for r in rows if r['expected_outcome'] in ('answer_as_reported','answer_with_attribution')]
    neg=[r for r in rows if r not in pos]
    return {'version':'mvp-fresh-answer-results-v1','cases':len(rows),'passed':sum(r['passed'] for r in rows),'failed_case_ids':[r['case_id'] for r in rows if not r['passed']], 'by_category':{k:{'cases':sum(r['category']==k for r in rows),'passed':sum(r['category']==k and r['passed'] for r in rows)} for k in sorted({r['category'] for r in rows})},'answerable_cases':len(pos),'answerable_passed':sum(r['passed'] for r in pos),'answerable_abstentions':sum(r['result']['status'] in ('insufficient_evidence','clarify','restricted') for r in pos),'nonanswer_cases':len(neg),'nonanswer_passed':sum(r['passed'] for r in neg),'unexpected_answers':sum(r['result']['status'] in ('answer_as_reported','answer_with_attribution') for r in neg),'lane_correct':sum(r['lane_correct'] for r in rows),'positive_citation_correct':sum(r['citation_correct'] is True for r in pos),'positive_reference_correct':sum(r['reference_correct'] is True for r in pos),'owner_review_attested_labels':len(rows),'independent_gold_labels':0,'historical_questions_reexecuted_for_scoring':0,'fresh_questions_same_corpus':True,'production_validated':False,'llm_calls':sum(r['result']['llm_called'] for r in rows),'network_calls':0,'dataset_sha256':cfg['dataset_sha256'],'config_sha256':prep.canonical_hash(cfg),'results_sha256':prep.canonical_hash(rows)}


def run(root):
    require(not (root/OUTPUT).exists(),'Results already exist; do not overwrite.')
    chunks,_,_,_,_=v1.verify_lineage(root); verify_baseline(root)
    historical=prep.read_json(root/v1.suff.gold.OUTPUT/'eval_cases.json')
    cases=make_cases(chunks,historical); cfg=config(root,cases)
    require(prep.read_json(root/DRAFT/'cases.json')==cases and prep.read_json(root/DRAFT/'config.json')==cfg,'Dataset or code changed since draft.')
    require((root/DRAFT/'review_labels.md').read_text(encoding='utf-8')==review(cases),'Review document changed.')
    with app.runtime(root) as (db,encode,_,__): rows=evaluate(cases,db,encode)
    s=summarize(rows,cfg)
    write_dir(root/OUTPUT,{'case_results.json':rows,'summary.json':s})
    return s


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--local-use-confirmed',action='store_true')
    sub=p.add_subparsers(dest='command',required=True); sub.add_parser('draft'); ev=sub.add_parser('evaluate'); ev.add_argument('--owner-reviewed-all-30-labels',action='store_true')
    a=p.parse_args()
    if not a.local_use_confirmed or (a.command=='evaluate' and not a.owner_reviewed_all_30_labels): p.error('Confirm local use and, for evaluation, actual owner label review.')
    try:
        os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1'); sys.addaudithook(ret.emb.block_network)
        print(json.dumps(draft(Path.cwd()) if a.command=='draft' else run(Path.cwd()),indent=2,ensure_ascii=False,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError) as exc: p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__': main()
