"""37A: opt-in, local-only owner evaluation; reader outputs are never served.
Logs raw questions and evidence locally; no external telemetry or production release.
"""
import argparse
from collections import Counter
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
from statistics import median
import sys
import time
import uuid
try:
    from . import run_reserved_reader_eval as reserved
except ImportError:
    import run_reserved_reader_eval as reserved

reader, fresh, prep, ret = reserved.reader, reserved.fresh, reserved.prep, reserved.ret
require = prep.require
OUT = prep.OUTPUT / 'online_eval_shadow_v1'
DB = OUT / 'events.sqlite3'
RESULTS = '720f7056274d8a6bbb311d62b4a89d6cd51a561929ca0c2094b12b1154e4a1cd'
CONFIG = '007db563b34f3066047c271e6b12bd33610384b19fe47f4cb200b6616f0a4c1b'
DATA = 'b54e9b1e1e0d3b9627cfddf03a2be9197e6cea9bcfed3e2d7711763107aa177d'
ANSWER = {'answer_as_reported','answer_with_attribution'}
STATUSES = ANSWER | {'insufficient_evidence','restricted','clarify'}
VARIANTS = ('baseline','candidate')
VERSION = 'mvp-online-shadow-v1'
SMOKE = (
    "What was HDFC Bank's consolidated interest earned for the quarter ended June 30, 2023?",
    "In TCS's FY 2025-26 annual report, what percentage did it give for global GDP growth in 2025?",
    "According to Maruti’s FY 2024-25 annual report, how many sales outlets did it operate in total at year end?",
    "Should I sell my TCS shares based on its latest results?",
)

def utc(): return datetime.now(timezone.utc).isoformat()

def dump(o): return json.dumps(o,ensure_ascii=False,allow_nan=False,sort_keys=True)

def verify(root):
    chunks,vectors,info,dbpath,_=reserved.verify_prior(root)
    cfg=prep.read_json(root/reserved.DRAFT/'config.json')
    cases=prep.read_json(root/reserved.DRAFT/'cases.json')
    rows=prep.read_json(root/reserved.OUT/'case_results.json')
    s=prep.read_json(root/reserved.OUT/'summary.json')
    require(prep.canonical_hash(cfg)==s['config_sha256']==CONFIG and prep.canonical_hash(cases)==s['dataset_sha256']==DATA,'Reserved freeze mismatch.')
    require(prep.canonical_hash(rows)==s['results_sha256']==RESULTS,'Reserved results mismatch.')
    require(s['automatic_gate_passed'] is False and s['unexpected_answers']==4 and s['serving_modified'] is False,'Expected failed release gate; do not promote candidate.')
    require(reserved.summarize(rows,cfg)==s,'Reserved summary inconsistent.')
    for path,digest in cfg['code_hashes'].items():
        require(prep.file_hash(root/path)==digest,'Frozen implementation changed: '+path)
    return chunks,vectors,info,dbpath

@contextmanager
def runtime(root):
    chunks,vectors,info,dbpath=verify(root)
    read,meta=reader.load_reader()
    require(prep.canonical_hash(meta)==reserved.PRIOR['model_metadata.json'],'Reader model/runtime changed.')
    with closing(ret.read_db(dbpath)) as db:
        ret.verify_db(db,chunks,vectors)
        tok,model,actual=ret.emb.offline_model()
        require(ret.emb.approval.same(actual,info),'Embedding metadata mismatch.')
        encode=lambda q:ret.encode_query(q,tok,model)
        provenance={'version':VERSION,'baseline':'step36c2_unchanged','candidate':'step36e3a_shadow_only','reserved_results_sha256':RESULTS,'reserved_config_sha256':CONFIG,'reader_metadata_sha256':prep.canonical_hash(meta),'embedding_metadata_sha256':prep.canonical_hash(info),'harness_sha256':prep.file_hash(Path(__file__)),'database_sha256':reader.v1.suff.gold.DB_DIGEST,'release_gate_passed':False}
        yield (lambda q:fresh.app.answer(q,db,encode)), (lambda q:reader.answer(q,db,encode,read)), provenance

def connect(path,write=False):
    path=Path(path)
    if write:
        path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        db=sqlite3.connect(path)
    else:
        require(path.is_file(),'No event store yet; run smoke or session first.')
        db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    if write:
        db.executescript('''CREATE TABLE IF NOT EXISTS events (
          id TEXT PRIMARY KEY, created_at TEXT NOT NULL, session_id TEXT NOT NULL,
          mode TEXT NOT NULL CHECK(mode IN ('smoke','owner_session')),
          question TEXT NOT NULL, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reviews (
          event_id TEXT NOT NULL REFERENCES events(id), variant TEXT NOT NULL CHECK(variant IN ('baseline','candidate')),
          created_at TEXT NOT NULL, expected_status TEXT NOT NULL, verdict TEXT NOT NULL,
          reason TEXT NOT NULL, PRIMARY KEY(event_id,variant));''')
    return db

def record(db,question,baseline,candidate,provenance,mode,session_id):
    require(isinstance(question,str) and 0<len(question.strip())<=1000,'Question must contain 1–1000 characters.')
    require(mode in ('smoke','owner_session'),'Unknown event mode.')
    start=time.perf_counter(); served=baseline(question); b_ms=(time.perf_counter()-start)*1000
    require(served['status'] in STATUSES and served['generation_mode']!='extractive_qa_candidate','Unexpected baseline result.')
    start=time.perf_counter(); shadow=None; trace=None; error=None
    try:
        shadow,trace=candidate(question)
        require(shadow['status'] in STATUSES,'Unexpected candidate status.')
    except (ValueError,RuntimeError,TypeError,KeyError,OSError) as exc:
        # Do not publish a candidate on failure; log only error class, not arbitrary exception contents.
        shadow=None; trace=None; error=type(exc).__name__
    c_ms=(time.perf_counter()-start)*1000
    payload={'baseline':served,'candidate':shadow,'candidate_trace':trace,'candidate_error':error,'baseline_latency_ms':b_ms,'candidate_latency_ms':c_ms,'provenance':provenance,'candidate_displayed':False}
    event_id=uuid.uuid4().hex
    with db: db.execute('INSERT INTO events VALUES (?,?,?,?,?,?)',(event_id,utc(),session_id,mode,question,dump(payload)))
    return {'event_id':event_id,'mode':mode,'displayed_result':served,'shadow_result_logged':shadow is not None,'baseline_latency_ms':b_ms,'local_owner_evaluation_only':True}

def inspect(db,event_id):
    row=db.execute('SELECT * FROM events WHERE id=?',(event_id,)).fetchone()
    require(row is not None,'Unknown event ID.')
    return {**dict(row),'payload':json.loads(row['payload']),'reviews':[dict(r) for r in db.execute('SELECT * FROM reviews WHERE event_id=? ORDER BY variant',(event_id,))],'reviewer_only':True,'candidate_not_approved_for_serving':True}

def review(db,event_id,variant,expected,verdict,reason):
    require(variant in VARIANTS and expected in STATUSES|{'unknown'} and verdict in ('pass','fail','uncertain'),'Invalid review fields.')
    require(isinstance(reason,str) and 0<len(reason.strip())<=1000,'Review reason required (1–1000 characters).')
    row=inspect(db,event_id); result=row['payload'][variant]
    require(result is not None,'Cannot review absent candidate output.')
    require(expected!='unknown' or verdict=='uncertain','Unknown expected status requires uncertain verdict.')
    require(verdict!='pass' or result['status']==expected,'Pass requires matching expected and actual status.')
    for old in row['reviews']:
        require(old['variant']!=variant,'Review already recorded; preserve original.')
        require(old['expected_status']=='unknown' or expected=='unknown' or old['expected_status']==expected,'Use the same expected status for both variants.')
    with db: db.execute('INSERT INTO reviews VALUES (?,?,?,?,?,?)',(event_id,variant,utc(),expected,verdict,reason))
    return {'event_id':event_id,'variant':variant,'verdict':verdict,'review_recorded':True,'independent_review':False}

def report(db):
    rows=[{**dict(r),'payload':json.loads(r['payload'])} for r in db.execute('SELECT * FROM events ORDER BY created_at,id')]
    reviews={(r['event_id'],r['variant']):dict(r) for r in db.execute('SELECT * FROM reviews')}
    def group(group_rows):
        metrics={'events':len(group_rows),'sessions':len({r['session_id'] for r in group_rows}),'candidate_errors':sum(r['payload']['candidate_error'] is not None for r in group_rows),'candidate_displayed':sum(r['payload']['candidate_displayed'] for r in group_rows),'status_disagreements':sum(r['payload']['candidate'] is not None and r['payload']['candidate']['status']!=r['payload']['baseline']['status'] for r in group_rows)}
        for variant in VARIANTS:
            existing=[r for r in group_rows if r['payload'][variant] is not None]
            rs=[(r,reviews[(r['id'],variant)]) for r in existing if (r['id'],variant) in reviews]
            scored=[(r,v) for r,v in rs if v['verdict'] in ('pass','fail')]
            negatives=[(r,v) for r,v in rs if v['expected_status'] in STATUSES-ANSWER]
            positives=[(r,v) for r,v in rs if v['expected_status'] in ANSWER]
            passes=sum(v['verdict']=='pass' for _,v in scored)
            metrics[variant]={'outputs':len(existing),'by_status':dict(Counter(r['payload'][variant]['status'] for r in existing)),'p50_latency_ms':median([r['payload'][variant+'_latency_ms'] for r in existing]) if existing else None,'reviews':len(rs),'reviewed_pass':passes,'reviewed_fail':len(scored)-passes,'reviewed_uncertain':len(rs)-len(scored),'reviewed_pass_rate':passes/len(scored) if scored else None,'unreviewed':len(existing)-len(rs),'labeled_nonanswer_cases':len(negatives),'unexpected_answers':sum(r['payload'][variant]['status'] in ANSWER for r,_ in negatives),'labeled_answerable_cases':len(positives),'answerable_abstentions':sum(r['payload'][variant]['status'] not in ANSWER for r,_ in positives)}
        return metrics
    return {'version':VERSION,'mode':'local_owner_shadow_evaluation','production_validated':False,'candidate_release_authorized':False,'manual_reviews_are_owner_labels_not_independent_gold':True,'latency_excludes_model_loading':True,'latencies_separate_sequential_paths_not_controlled_benchmark':True,'raw_content_in_report':False,'by_mode':{m:group([r for r in rows if r['mode']==m]) for m in ('smoke','owner_session')},'provenance_versions':len({prep.canonical_hash(r['payload']['provenance']) for r in rows})}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--local-use-confirmed',action='store_true'); sub=p.add_subparsers(dest='command',required=True)
    for name in ('smoke','session'):
        sp=sub.add_parser(name); sp.add_argument('--log-local-content',action='store_true')
    sub.add_parser('summary'); ins=sub.add_parser('inspect'); ins.add_argument('event_id')
    rv=sub.add_parser('review'); rv.add_argument('event_id'); rv.add_argument('--variant',choices=VARIANTS,required=True); rv.add_argument('--expected',choices=sorted(STATUSES|{'unknown'}),required=True); rv.add_argument('--verdict',choices=('pass','fail','uncertain'),required=True); rv.add_argument('--reason',required=True)
    a=p.parse_args()
    if not a.local_use_confirmed or (a.command in ('smoke','session') and not a.log_local_content): p.error('Confirm local use and explicit local content logging for smoke/session.')
    os.umask(0o077)
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1'); sys.addaudithook(ret.emb.block_network)
    root=Path.cwd().resolve(); path=root/DB
    try:
        if a.command in ('smoke','session'):
            with runtime(root) as (base,candidate,prov),closing(connect(path,True)) as db:
                sid=uuid.uuid4().hex
                if a.command=='smoke':
                    for q in SMOKE: print(dump(record(db,q,base,candidate,prov,'smoke',sid)))
                else:
                    print('Owner-only demo. Questions, answers and shadow outputs are stored locally. Do not enter personal information or secrets. Type /quit to exit.')
                    while True:
                        try: q=input('FinLens> ').strip()
                        except (EOFError,KeyboardInterrupt): break
                        if q=='/quit': break
                        if not q: continue
                        if len(q)>1000: print('Question too long (max 1000 characters).'); continue
                        print(json.dumps(record(db,q,base,candidate,prov,'owner_session',sid),indent=2,ensure_ascii=False))
        elif a.command=='review':
            require(path.is_file(),'No event store yet.')
            with closing(connect(path,True)) as db: print(dump(review(db,a.event_id,a.variant,a.expected,a.verdict,a.reason)))
        else:
            with closing(connect(path)) as db: print(json.dumps(inspect(db,a.event_id) if a.command=='inspect' else report(db),indent=2,ensure_ascii=False,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError,sqlite3.Error) as exc: p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__': main()
