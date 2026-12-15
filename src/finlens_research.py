"""38B.4: loopback research UI, bounded pair planning and explicit prior-turn context."""
import argparse
from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time
import uuid
try:
    from . import finlens_conversational as conv, compare_financial_pairs as calc
except ImportError:
    import finlens_conversational as conv, compare_financial_pairs as calc
ui,shadow=conv.ui,conv.shadow
ASSETS=Path(__file__).resolve().parent/'finlens_research_assets'
DB=shadow.prep.OUTPUT/'research_ui_v1'/'events.sqlite3'
VERSION='step38b4_bounded_research_ui_v1'
TCS=r'(?:tcs|tata consultancy services)'
RIL=r'(?:reliance(?: industries(?: limited)?)?|ril)'
BOTH=rf'(?:{TCS} (?:and|vs\.?|versus) {RIL}|{RIL} (?:and|vs\.?|versus) {TCS})'
FY24=r'(?:fy\s*(?:24|2024|2023-24)|(?:31 march 2024|march 31,? 2024|2024-03-31))'
FY25=r'(?:fy\s*(?:25|2025|2024-25)|(?:31 march 2025|march 31,? 2025|2025-03-31))'
EXAMPLES=("Compare TCS and Reliance consolidated total assets as of March 31, 2024?", "Compare TCS and Reliance consolidated revenue from operations for FY25?", "Calculate TCS consolidated reported YoY revenue growth from FY24 to FY25?", "Calculate Reliance consolidated reported YoY revenue growth from FY24 to FY25?")
FOLLOW='What is the absolute difference?'
NAMES={'TCS':'TCS','RELIANCE':'Reliance Industries'}

def normalize(q):return ' '.join(conv.router.normalize(q).strip().rstrip('?').split())

def plan(q,previous=None):
    """Full-string grammar: never silently drop qualifiers, dates, or extra companies."""
    s=normalize(q)
    if s in ('what is the absolute difference','what is the difference','show the absolute difference','how much is the difference'):
        return (previous,'absolute_difference') if previous in ('P1','P2') else ('clarify',None)
    for lead,op in ((r'compare','side_by_side'),(r'(?:calculate|show) the absolute difference between','absolute_difference')):
        if re.fullmatch(rf'{lead} {BOTH} consolidated total assets (?:as of|as at|for|in) {FY24}',s):return 'P1',op
        if re.fullmatch(rf'{lead} {BOTH} consolidated revenue from operations (?:for|in|for the year ended) {FY25}',s):return 'P2',op
    for name,pair in ((TCS,'P3'),(RIL,'P4')):
        if re.fullmatch(rf'(?:calculate|show|what was) {name}(?:\'s|\')? consolidated reported (?:yoy|year-over-year|year over year) revenue(?: from operations)? growth from {FY24} to {FY25}',s):return pair,'reported_yoy_growth'
    # Only explicit pair operations bypass the historical policy. Unsupported arithmetic cannot fall back to a lookup.
    if re.search(r'\b(?:compar\w*|versus|vs|difference|yoy|qoq|calculate|compute|rank|outperform|ratio|organic|constant.scope)\b',s):return 'restricted',None
    return None,None


def nonanswer(status,answer):return {'status':status,'answer':answer,'sources':[],'supporting_spans':[],'latency_ms':0.0,'release_authorized':False}

def pair_result(p,a,pair,operation):
    start=time.perf_counter(); r=calc.calculate(p,a,pair,operation)
    metric=r['operands'][0]['metric'].replace('_',' ')
    if operation=='side_by_side':answer=f'As-reported consolidated {metric} comparison (INR crore).'
    elif operation=='absolute_difference':answer=f'Absolute difference in reported consolidated {metric} (INR crore).'
    else:answer=f'{NAMES[r["operands"][0]["ticker"]]} reported consolidated revenue from operations growth, FY24 to FY25.'
    return {'status':r['status'],'answer':answer,'sources':[o['source'] for o in r['operands']], 'supporting_spans':[],'latency_ms':(time.perf_counter()-start)*1000,'release_authorized':False,'comparison':r}

class App(ui.App):
    def __init__(self,root,db,base,candidate,prov,packet,auth):
        super().__init__(root,db,lambda q:conv.improved(q,base),candidate,prov)
        self.packet,self.auth=packet,auth
        db.execute('CREATE TABLE IF NOT EXISTS research_turns (id TEXT PRIMARY KEY, session_id TEXT NOT NULL, created_at TEXT NOT NULL, question TEXT NOT NULL, prior_id TEXT, route TEXT NOT NULL, payload TEXT NOT NULL)');db.commit()
    def ask(self,body):
        if not isinstance(body,dict) or set(body)!={'question','prior_id'} or not isinstance(body['question'],str):raise ValueError('Invalid question envelope.')
        q=body['question'].strip(); prior=body['prior_id']
        if not 1<=len(q)<=1000 or (prior is not None and (not isinstance(prior,str) or not re.fullmatch('[a-f0-9]{32}',prior))):raise ValueError('Invalid question or context.')
        previous=None
        if prior:
            row=self.db.execute('SELECT payload FROM research_turns WHERE id=? AND session_id=?',(prior,self.session)).fetchone()
            if row:
                previous=json.loads(row[0]).get('comparison',{}).get('pair_id')
        pair,op=plan(q,previous)
        if pair in calc.OPERATIONS:
            # Recheck on-disk grant and evidence on each authorized operation (fail closed if altered).
            p,a=calc.authorization(self.root)
            if shadow.prep.canonical_hash(a)!=shadow.prep.canonical_hash(self.auth):raise ValueError('Authorization changed; restart after review.')
            r=pair_result(p,a,pair,op); route='authorized_pair'
        elif pair=='clarify':
            r=nonanswer('clarify','Ask for a supported company comparison first, then ask for its absolute difference.');route='context_clarification'
        elif pair=='restricted':
            r=nonanswer('restricted','Only the four locally authorized TCS/Reliance comparisons and reported growth calculations are supported. Other calculations, comparisons and investment advice are not enabled.');route='unsupported_operation'
        else:
            r=super().ask({'question':q});route='single_lookup_shadow'
        event_id=r.get('event_id') or uuid.uuid4().hex;r['event_id']=event_id
        with self.db:self.db.execute('INSERT INTO research_turns VALUES (?,?,?,?,?,?,?)',(event_id,self.session,shadow.utc(),q,prior,route,shadow.dump(r)))
        return r

def report(db):
    rows=db.execute('SELECT route,payload FROM research_turns').fetchall()
    return {'version':VERSION,'turns':len(rows),'routes':dict(Counter(r[0] for r in rows)),'statuses':dict(Counter(json.loads(r[1])['status'] for r in rows)),'single_lookup_shadow':shadow.report(db),'candidate_release_authorized':False,'production_validated':False,'raw_content_in_summary':False}

class Handler(ui.Handler):
    def do_GET(self):
        if self.path not in ('/','/style.css','/app.js'):return super().do_GET()
        if not self.allowed():return self.json(403,{'error':'Local access only.'})
        if self.path=='/':return self.response(200,(ASSETS/'index.html').read_text().replace('__TOKEN__',self.server.app.token).encode(),'text/html; charset=utf-8')
        return self.response(200,(ASSETS/self.path[1:]).read_bytes(),'text/css; charset=utf-8' if self.path.endswith('.css') else 'text/javascript; charset=utf-8')
    def do_POST(self):
        app=self.server.app
        if not self.allowed() or self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}' or not secrets.compare_digest(self.headers.get('X-FinLens-Token','').encode(),app.token.encode()):return self.json(403,{'error':'Local session required.'})
        if self.path!='/api/ask':return self.json(404,{'error':'Not found.'})
        if self.headers.get_content_type()!='application/json' or self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:return self.json(400,{'error':'Invalid request.'})
        try:n=int(self.headers['Content-Length'])
        except (ValueError,TypeError):n=0
        if not 1<=n<=ui.MAX_BODY:return self.json(400,{'error':'Invalid request size.'})
        try:
            body=json.loads(self.rfile.read(n))
            if not isinstance(body,dict) or set(body)!={'question','prior_id'} or not isinstance(body['question'],str) or not 1<=len(body['question'].strip())<=1000 or (body['prior_id'] is not None and (not isinstance(body['prior_id'],str) or not re.fullmatch('[a-f0-9]{32}',body['prior_id']))):raise ValueError()
        except (ValueError,UnicodeError,OSError):return self.json(400,{'error':'Invalid question or context.'})
        try:return self.json(200,app.ask(body))
        except Exception as exc:
            print('Local research request failed: '+type(exc).__name__,file=sys.stderr,flush=True)
            return self.json(500,{'error':'Local answer could not be completed. Check the terminal.'})

def check(p,a,base):
    rows=[]
    cases=[(EXAMPLES[0],None,'P1','side_by_side',None),(EXAMPLES[1],None,'P2','side_by_side',None),(EXAMPLES[2],None,'P3','reported_yoy_growth','5.99'),(EXAMPLES[3],None,'P4','reported_yoy_growth','7.18'),(FOLLOW,'P1','P1','absolute_difference','1609537'),(FOLLOW,'P2','P2','absolute_difference','724812'),(FOLLOW,None,'clarify',None,None),('Compare HDFC Bank and ICICI Bank consolidated assets for FY25?',None,'restricted',None,None),('Calculate TCS organic revenue growth from FY24 to FY25?',None,'restricted',None,None),('Compare TCS and Reliance standalone revenue from operations for FY25?',None,'restricted',None,None),('Compare TCS and Reliance consolidated revenue from operations for FY25 in USD?',None,'restricted',None,None),('Compare TCS and Reliance consolidated total assets for FY25?',None,'restricted',None,None)]
    for i,(q,prior,pair,op,value) in enumerate(cases,1):
        actual=plan(q,prior);passed=actual==(pair,op)
        if passed and pair in calc.OPERATIONS:
            r=pair_result(p,a,pair,op);passed=r['comparison']['value']==value and len(r['sources'])==2
        rows.append({'test':i,'expected_pair_or_route':pair,'operation':op,'passed':passed})
    single=[]
    for i,(q,expected,ref) in enumerate(conv.CHECKS,1):
        route,_=plan(q)
        if route=='restricted': r={'status':'restricted'}
        elif route is None:r=conv.improved(q,base)
        else:r={'status':'unexpected_route'}
        passed=r['status']==expected and (ref is None or (ref==r.get('value') if expected=='answer_as_reported' else ref.casefold() in r.get('answer','').casefold()))
        single.append({'test':i,'expected':expected,'actual':r['status'],'passed':passed})
    return {'version':VERSION,'pair_routing_cases':len(rows),'pair_routing_passed':sum(r['passed'] for r in rows),'checks':rows,'single_lookup_diagnostic_cases':len(single),'single_lookup_diagnostic_passed':sum(r['passed'] for r in single),'single_lookup_checks':single,'independent_holdout':False,'production_validated':False,'candidate_release_authorized':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--local-use-confirmed',action='store_true');p.add_argument('--log-local-content',action='store_true');p.add_argument('--check',action='store_true');p.add_argument('--summary',action='store_true');p.add_argument('--port',type=int,default=8765);a=p.parse_args()
    if not a.local_use_confirmed or (not (a.check or a.summary) and not a.log_local_content) or (a.check and a.summary) or not 1024<=a.port<=65535:p.error('Confirm local owner use; choose one mode; explicit logging required for UI.')
    os.umask(0o077);os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1');sys.addaudithook(shadow.ret.emb.block_network);root=Path.cwd().resolve()
    try:
        if a.summary:
            with closing(shadow.connect(root/DB)) as db:print(json.dumps(report(db),indent=2));return 0
        packet,auth=calc.authorization(root)
        with shadow.runtime(root) as (base,candidate,prov):
            if a.check:
                s=check(packet,auth,base);print(json.dumps(s,indent=2));return int(s['pair_routing_passed']!=s['pair_routing_cases'] or s['single_lookup_diagnostic_passed']!=s['single_lookup_diagnostic_cases'])
            prov={**prov,'baseline':conv.VERSION,'research_ui':VERSION,'research_code_sha256':shadow.prep.file_hash(Path(__file__)),'pair_authorization_sha256':shadow.prep.canonical_hash(auth)}
            with closing(shadow.connect(root/DB,True)) as db,ui.LocalServer(('127.0.0.1',a.port),Handler) as server:
                server.app=App(root,db,base,candidate,prov,packet,auth);print(f'FinLens research pilot: http://127.0.0.1:{a.port}/',flush=True);print('Local raw logs; no secrets. Ctrl+C to stop.',flush=True)
                try:server.serve_forever()
                except KeyboardInterrupt:print('\nStopped.')
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError,ArithmeticError,shadow.sqlite3.Error) as exc:p.exit(1,f'STOP: {exc}\n')
    return 0
if __name__=='__main__':sys.exit(main())
