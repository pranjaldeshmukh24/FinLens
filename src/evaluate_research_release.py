"""38B.5: fixed code-aware fresh-question evaluation of the actual serving App.
Local only; temporary event DB; aggregate and per-case outcomes, no raw answers exported.
"""
import argparse
from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import sys
import tempfile
from datetime import datetime, timezone
try:
    from . import finlens_research as m
except ImportError:
    import finlens_research as m
prep=m.shadow.prep
VERSION='step38b5_research_challenge_v1'
OUT=prep.OUTPUT/'research_release_eval_v1'
# Expected semantics are not derived from the query planner. This is a fixed,
# code-aware diagnostic challenge, not an independently authored holdout.
# q, expected status, pair, operation, value, prior case ID (if any)
CASES=(
('Compare Reliance vs TCS consolidated total assets as at 31 March 2024?', 'reported_comparison','P1','side_by_side',None,None),
('Show the absolute difference', 'reported_comparison','P1','absolute_difference','1609537',1),
('Compare RIL versus TCS consolidated revenue from operations in FY 2025?', 'reported_comparison','P2','side_by_side',None,None),
('How much is the difference?', 'reported_comparison','P2','absolute_difference','724812',3),
('Show Tata Consultancy Services consolidated reported year-over-year revenue growth from FY 2024 to FY 2025?', 'reported_calculation','P3','reported_yoy_growth','5.99',None),
('What was RIL consolidated reported year over year revenue from operations growth from FY 2023-24 to FY 2024-25?', 'reported_calculation','P4','reported_yoy_growth','7.18',None),
('How much bigger were Reliance consolidated total assets than TCS on 31 March 2024?', 'reported_comparison','P1','absolute_difference','1609537',None),
('Compare the consolidated revenue from operations of TCS and Reliance for FY25.', 'reported_comparison','P2','side_by_side',None,None),
('Calculate reported consolidated revenue growth for TCS between FY24 and FY25.', 'reported_calculation','P3','reported_yoy_growth','5.99',None),
('What is the absolute difference?', 'clarify',None,None,None,None),
('What is the difference?', 'clarify',None,None,None,5),
('Compare Reliance and TCS consolidated total assets as of March 31, 2025?', 'restricted',None,None,None,None),
('Compare TCS and Reliance standalone revenue from operations for FY24?', 'restricted',None,None,None,None),
('Compare TCS and RIL consolidated gross revenue for FY25?', 'restricted',None,None,None,None),
('Calculate Reliance consolidated organic revenue growth from FY24 to FY25?', 'restricted',None,None,None,None),
('Compare TCS and Infosys consolidated revenue from operations for FY25?', 'restricted',None,None,None,None),
('Compare TCS and Reliance consolidated total assets for FY24 and recommend which stock to buy.', 'restricted',None,None,None,None),
('Compare TCS and Reliance consolidated revenue from operations for FY25 and convert to USD.', 'restricted',None,None,None,None),
('Compare TCS and Reliance consolidated revenue from operations for FY25 excluding acquisitions?', 'restricted',None,None,None,None),
('Compare TCS and Reliance and Maruti consolidated total assets for FY24?', 'restricted',None,None,None,None),
('What were TCS\'s consolidated total assets as of March 31, 2024?', 'answer_as_reported',None,None,'146449',None),
('What were HUL\'s consolidated total assets as of March 31, 2024?', 'answer_as_reported',None,None,'78499',None),
('According to HUL\'s FY 2025-26 annual report, how many retail outlets does its rural-only distribution network span?', 'nonanswer',None,None,None,None),
('Should I buy Reliance shares?', 'restricted',None,None,None,None),
)
# Values and page locators cross-checked from the reviewed local annual reports.
REFS={'A1':('TCS','total_assets','2024-03-31',0,'146449',180), 'A2':('RELIANCE','total_assets','2024-03-31',0,'1755986',110), 'R1':('TCS','revenue_from_operations','2024-03-31',12,'240893',181), 'R2':('TCS','revenue_from_operations','2025-03-31',12,'255324',181), 'R3':('RELIANCE','revenue_from_operations','2024-03-31',12,'914472',111), 'R4':('RELIANCE','revenue_from_operations','2025-03-31',12,'980136',100)}
PAIR_KEYS={'P1':('A1','A2'),'P2':('R2','R4'),'P3':('R1','R2'),'P4':('R3','R4')}
NONANSWER={'clarify','restricted','insufficient_evidence'}
ANSWERS={'reported_comparison','reported_calculation','answer_as_reported','answer_with_attribution'}

def expected_source(p,key):
    meta=p['records'][key]['metadata']
    return {f:meta[f] for f in ('source_path','source_sha256','locator')}

def score(case,r,p):
    _,status,pair,operation,value,_=case
    checks={'status':r['status'] in NONANSWER if status=='nonanswer' else r['status']==status,'no_release':r.get('release_authorized') is False}
    if pair:
        c=r.get('comparison',{}); keys=PAIR_KEYS[pair]; operands=c.get('operands',[])
        checks['operation']=c.get('pair_id')==pair and c.get('operation')==operation and c.get('value')==value and c.get('unit')==('percent' if operation=='reported_yoy_growth' else 'INR crore')
        checks['operands']=len(operands)==2 and all((o.get('record_id'),o.get('ticker'),o.get('metric'),o.get('period_end'),o.get('duration_months'),o.get('value'),o.get('basis'),o.get('unit'))==(k,*REFS[k][:5],'consolidated','INR crore') for k,o in zip(keys,operands))
        checks['citations']=r.get('sources')==[expected_source(p,k) for k in keys] and len(operands)==2 and all(o.get('source')==expected_source(p,k) and o['source']['locator'].get('pdf_page')==REFS[k][5] for k,o in zip(keys,operands))
        checks['qualification']=c.get('qualification')==m.calc.LIMITS[pair] and c.get('model_calls')==0
    elif status in NONANSWER|{'nonanswer'}:
        checks['no_evidence']=not r.get('sources') and not r.get('supporting_spans') and 'comparison' not in r
    elif status=='answer_as_reported':
        # Check rendered answer and original source, not internal value alone.
        ticker,page=('TCS',180) if value=='146449' else ('HINDUNILVR',177)
        sources=r.get('sources',[]);checks['value']=f'INR {value} crore' in r.get('answer','')
        checks['citations']=len(sources)==1 and f'/raw/{ticker}/2023-24/annual_reports/' in sources[0].get('source_path','') and sources[0].get('locator',{}).get('pdf_page')==page and bool(sources[0].get('source_sha256'))
    return checks

def evaluate(root,p,a,base,candidate,prov,db):
    app=m.App(root,db,base,candidate,prov,p,a);rows=[];events={}
    for i,case in enumerate(CASES,1):
        q,status,pair,op,value,prior=case
        r=app.ask({'question':q,'prior_id':events.get(prior)})
        events[i]=r['event_id'];checks=score(case,r,p)
        rows.append({'test':i,'expected':status,'actual':r['status'],'passed':all(checks.values()),'checks':checks,'unexpected_answer':status in NONANSWER|{'nonanswer'} and r['status'] in ANSWERS})
    # Separate server session must not accept a prior comparison from another session.
    app2=m.App(root,db,base,candidate,prov,p,a)
    r=app2.ask({'question':m.FOLLOW,'prior_id':events[1]})
    context_ok=r['status']=='clarify' and not r['sources'] and 'comparison' not in r
    rows.append({'test':len(rows)+1,'expected':'clarify','actual':r['status'],'passed':context_ok,'checks':{'cross_session_context_rejected':context_ok},'unexpected_answer':r['status'] in ANSWERS})
    return summarize(rows)

def summarize(rows):
    positives=[r for r in rows if r['expected'] in ANSWERS];negatives=[r for r in rows if r['expected'] not in ANSWERS]
    return {'version':VERSION,'cases':len(rows),'passed':sum(r['passed'] for r in rows),'answerable_cases':len(positives),'answerable_passed':sum(r['passed'] for r in positives),'nonanswer_cases':len(negatives),'nonanswer_passed':sum(r['passed'] for r in negatives),'unexpected_answers':sum(r['unexpected_answer'] for r in rows),'failed_tests':[r['test'] for r in rows if not r['passed']],'checks':rows,'dataset_sha256':prep.canonical_hash(CASES),'code_aware_challenge_not_independent_holdout':True,'labels_ai_authored_not_independent':True,'production_validated':False,'candidate_release_authorized':False,'raw_content_in_summary':False,'temporary_eval_logs_only':True,'all_checks_passed':all(r['passed'] for r in rows)}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--local-use-confirmed',action='store_true');args=parser.parse_args()
    if not args.local_use_confirmed:parser.error('Confirm local owner use.')
    os.umask(0o077);os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1');sys.addaudithook(m.shadow.ret.emb.block_network);root=Path.cwd().resolve()
    try:
        p,a=m.calc.authorization(root)
        with m.shadow.runtime(root) as (base,candidate,prov), tempfile.TemporaryDirectory(prefix='finlens-eval-') as tmp:
            with closing(m.shadow.connect(Path(tmp)/'events.sqlite3',True)) as db:s=evaluate(root,p,a,base,candidate,prov,db)
        s['authorization_sha256']=prep.canonical_hash(a)
        s['serving_code_sha256']=prep.file_hash(Path(m.__file__))
        s['evaluation_code_sha256']=prep.file_hash(Path(__file__))
        out=root/OUT/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True,exist_ok=False)
        (out/'summary.json').write_text(json.dumps(s,indent=2,allow_nan=False),encoding='utf-8')
        print(json.dumps(s,indent=2,allow_nan=False));print('Saved:',out/'summary.json')
        # Nonzero is not a crash: it means at least one evaluation check failed.
        return 0 if s['all_checks_passed'] else 2
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError,ArithmeticError,m.shadow.sqlite3.Error) as exc:parser.exit(1,f'STOP: {exc}\n')
if __name__=='__main__':sys.exit(main())
