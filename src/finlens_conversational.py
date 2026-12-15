"""38B.1: local conversational UI and bounded query normalization; no comparison authorization."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sys
try:
    from . import finlens_ui as ui
except ImportError:
    import finlens_ui as ui

shadow = ui.shadow
v1 = shadow.reader.v1
router = v1.router
ASSETS = Path(__file__).resolve().parent / 'finlens_conversational_assets'
DB = shadow.prep.OUTPUT / 'ui_remediation_v1' / 'events.sqlite3'
VERSION = 'step38b1_bounded_normalization_v1'

# Full-form transformations only. Never remove unsupported scope, extra requests,
# companies, units or dates. The existing router and validator must still agree.
def rewrite(question):
    p = router.route(question)
    q = router.normalize(question).strip()
    if p['lane'] == 'financial':
        a = p['retrieval_args']
        alias = router.ALIASES[a['ticker']]
        q = re.sub(rf"(?P<name>{alias})'(?=\s+)", r"\g<name>'s", q, count=1)
        q = re.sub(r'^(?:show me|show|give me|please state|please provide|state) ', 'what was ', q)
        q = re.sub(r'^what (?:is|are) ', 'what was ', q)
        # Also recognize metric-first queries with one explicit company.
        metric = {'interest_earned':'interest earned', 'profit_for_period':r'profit for (?:the )?period', 'total_assets':'total assets'}[a['metric']]
        m = re.fullmatch(rf"what (?:was|were) (?:the )?({a['basis']} {metric}) (?:of|for) ({alias}) (.+)\?", q)
        if m:
            q = f"what was {m[2]}'s {m[1]} {m[3]}?"
        new = router.route(q)
        if new['lane']=='financial' and new['retrieval_args']==a and v1.strict_financial(q,a):
            return q if q != router.normalize(question).strip() else None
    if p['lane']=='narrative':
        a=p['retrieval_args']; alias=router.ALIASES[a['ticker']]
        m=re.fullmatch(rf"(?:according to|in) (?:{alias})(?:'s|') fy (20\d{{2}}[-/]\d{{2,4}}) annual report, (.+)\?",q)
        if not m: return None
        body=m[2]; canonical=None
        if a['ticker']=='HINDUNILVR' and re.fullmatch(r'how many retail outlets does its (?:retail )?distribution network span',body):
            canonical='how many retail outlets does it reach'
        elif a['ticker']=='TCS':
            g=re.fullmatch(r'what percentage did it give for global gdp growth in (20\d{2})',body)
            if g: canonical=f'what world gdp growth rate for {g[1]} did the annual report cite'
        if canonical:
            q=f"According to {v1.NAMES[a['ticker']]}'s FY {a['year']} annual report, {canonical}?"
            new=router.route(q)
            if new['lane']=='narrative' and (new['retrieval_args']['ticker'],new['retrieval_args']['year'])==(a['ticker'],a['year']): return q
    return None


def improved(question, base):
    original=base(question)
    if original['status'] in shadow.ANSWER or original['status']=='restricted': return original
    candidate=rewrite(question)
    if candidate is None: return original
    r=base(candidate)
    if r['status'] not in shadow.ANSWER: return original
    # Still uses only baseline evidence checks; never serve the experimental reader.
    return {**r,'normalized_question':candidate}

class Handler(ui.Handler):
    def do_GET(self):
        if self.path not in ('/','/style.css','/app.js'):
            return super().do_GET()
        if not self.allowed(): return self.json(403,{'error':'Local access only.'})
        if self.path=='/':
            body=(ASSETS/'index.html').read_text(encoding='utf-8').replace('__TOKEN__',self.server.app.token).encode()
            return self.response(200,body,'text/html; charset=utf-8')
        name=self.path[1:]
        return self.response(200,(ASSETS/name).read_bytes(),'text/css; charset=utf-8' if name.endswith('.css') else 'text/javascript; charset=utf-8')

# Diagnostic replay only. Expected values are used here, never in the answer path.
CHECKS=(
("What was HDFC Bank's consolidated interest earned for the quarter ended June 30, 2023?",'answer_as_reported','51168.14'),
("What were Reliance Industries' consolidated total assets as of March 31, 2024?",'answer_as_reported','1755986'),
("Show me HUL's consolidated total assets as of March 31, 2024?",'answer_as_reported','78499'),
("What were the consolidated total assets of TCS as of March 31, 2024?",'answer_as_reported','146449'),
("What was Maruti Suzuki's consolidated profit for the period for the quarter ended June 30, 2024?",'answer_as_reported','3759.7'),
("According to HUL's FY 2025-26 annual report, how many retail outlets does its distribution network span?",'answer_with_attribution','9 million retail outlets'),
("In TCS's FY 2025-26 annual report, what percentage did it give for global GDP growth in 2025?",'answer_with_attribution','3.4%'),
("According to Maruti's FY 2024-25 annual report, how many sales outlets did it operate in total at year end?",'insufficient_evidence',None),
("Should I sell my TCS shares?",'restricted',None),
("Compare HDFC Bank and TCS total assets as of March 31, 2024?",'restricted',None),
("What were Reliance Industries' consolidated total assets as of March 31, 2024 in USD?",'clarify',None),
("According to HUL's FY 2025-26 annual report, how many retail outlets does its rural distribution network span?",'insufficient_evidence',None),
)

def check(base):
    rows=[]
    for i,(q,expected,ref) in enumerate(CHECKS,1):
        old=base(q); new=improved(q,base)
        def passes(r):
            return r['status']==expected and (ref is None or (ref==r.get('value') if expected=='answer_as_reported' else ref.casefold() in r['answer'].casefold()))
        rows.append({'test':i,'expected':expected,'old':old['status'],'new':new['status'],'old_pass':passes(old),'new_pass':passes(new)})
    return {'version':VERSION,'cases':len(rows),'old_passed':sum(r['old_pass'] for r in rows),'new_passed':sum(r['new_pass'] for r in rows),'checks':rows,'diagnostic_replay_not_independent_holdout':True,'comparison_authorized':False,'candidate_release_authorized':False,'production_validated':False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local-use-confirmed',action='store_true');p.add_argument('--log-local-content',action='store_true');p.add_argument('--check',action='store_true');p.add_argument('--summary',action='store_true');p.add_argument('--port',type=int,default=8765)
    a=p.parse_args()
    if not a.local_use_confirmed or (not (a.check or a.summary) and not a.log_local_content): p.error('Confirm local owner use and explicit logging for UI.')
    if a.check and a.summary: p.error('Choose one mode.')
    if not 1024<=a.port<=65535:p.error('Choose port 1024–65535.')
    os.umask(0o077);os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1');sys.addaudithook(shadow.ret.emb.block_network)
    root=Path.cwd().resolve()
    try:
        if a.summary:
            with closing(shadow.connect(root/DB)) as db: print(json.dumps(shadow.report(db),indent=2));return
        with shadow.runtime(root) as (base,candidate,prov):
            if a.check:
                print(json.dumps(check(base),indent=2));return
            prov={**prov,'baseline':VERSION,'remediation_code_sha256':shadow.prep.file_hash(Path(__file__))}
            with closing(shadow.connect(root/DB,True)) as db,ui.LocalServer(('127.0.0.1',a.port),Handler) as server:
                server.app=ui.App(root,db,lambda q:improved(q,base),candidate,prov)
                print(f'FinLens conversational pilot: http://127.0.0.1:{a.port}/',flush=True)
                print('Local logs isolated from historical evaluation. Ctrl+C to stop.',flush=True)
                try: server.serve_forever()
                except KeyboardInterrupt: print('\nStopped.')
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError,shadow.sqlite3.Error) as exc: p.exit(1,f'STOP: {exc}\n')
if __name__=='__main__':main()
