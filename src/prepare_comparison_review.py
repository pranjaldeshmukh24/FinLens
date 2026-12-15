"""Step 38B.2: bounded, local comparison evidence review. No permissions granted."""
import argparse
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from html import escape
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
try:
    from . import build_local_embeddings as emb
except ImportError:
    import build_local_embeddings as emb

prep = emb.prep
require = prep.require
OUT = prep.OUTPUT / 'comparison_readiness_v1'
VERSION = 'step38b2_pair_review_v1'
# Stable selection by semantic key; no values hardcoded. Both original annual filings.
SPECS = {
    'A1': ('TCS','total_assets','2024-03-31',0),
    'A2': ('RELIANCE','total_assets','2024-03-31',0),
    'R1': ('TCS','revenue_from_operations','2024-03-31',12),
    'R2': ('TCS','revenue_from_operations','2025-03-31',12),
    'R3': ('RELIANCE','revenue_from_operations','2024-03-31',12),
    'R4': ('RELIANCE','revenue_from_operations','2025-03-31',12),
}
PAIRS = {
    'P1': ('A1','A2','cross_company','FY24 total assets side-by-side / absolute difference'),
    'P2': ('R2','R4','cross_company','FY25 revenue from operations side-by-side / absolute difference'),
    'P3': ('R1','R2','cross_period','TCS FY25 vs FY24 revenue growth'),
    'P4': ('R3','R4','cross_period','Reliance FY25 vs FY24 revenue growth'),
}


def select(queue, candidates, chunks):
    old = prep.index_records(chunks)
    rows = {}
    for key, (ticker, metric, date, duration) in SPECS.items():
        matches = [r for r in queue if (r.get('ticker'),r.get('metric'),r.get('period_end'),r.get('duration_months')) == (ticker,metric,date,duration) and r.get('basis')=='consolidated' and r.get('evidence_type')=='annual']
        require(len(matches)==1, f'{key}: missing or ambiguous evidence.')
        m=matches[0]; eid=m['evidence_id']
        require(m['review_status']==prep.ELIGIBLE and not m['hold_reasons'], f'{key}: held evidence.')
        require(m['unit']=='INR crore' and m['period_kind']==('duration' if duration else 'point_in_time') and m['reporting_version']=='original_annual_current_column',f'{key}: wrong unit/period/version.')
        require(all(m.get(f) is False for f in prep.FLAGS), f'{key}: unexpected permission.')
        c=candidates[eid]
        require(all(c.get(k)==v for k,v in m.items()), f'{key}: candidate metadata mismatch.')
        value=c.get('value')
        require(isinstance(value,str) and bool(value.strip()),f'{key}: missing value.')
        try: require(Decimal(value).is_finite(), f'{key}: nonfinite value.')
        except InvalidOperation as exc: raise ValueError(f'{key}: invalid value.') from exc
        source=c['source_record']; rev=source.get('source_review') or {}
        label=source.get('source_label') or source.get('source_text_line')
        original_value=source.get('original_value') or rev.get('original_value') or rev.get('source_value')
        original_unit=source.get('original_unit') or rev.get('original_unit') or rev.get('unit')
        require(all(isinstance(x,str) and x.strip() for x in (label,original_value,original_unit)),f'{key}: original label/value/unit missing.')
        prior=old.get(eid)
        require((prior is not None)==(key.startswith('A')),f'{key}: unexpected prior approval.')
        if prior:
            require(prior['approved_for_local_retrieval'] is True and prior['value']==value and prior['candidate_sha256']==prep.canonical_hash(c),f'{key}: prior record mismatch.')
            require(all(prior.get(f) is False for f in prep.FLAGS if f!='approved_for_local_retrieval'),f'{key}: unexpected prior permission.')
        rows[key]={'metadata':m,'candidate_sha256':prep.canonical_hash(c),'prior_chunk_id':prior['chunk_id'] if prior else None,'value':value,'original_value':original_value,'original_unit':original_unit,'source_label':label}
    return {'version':VERSION,'queue_sha256':prep.canonical_hash(queue),'frozen_chunks_sha256':prep.canonical_hash(chunks),'records':rows,'pairs':{key:{'left':a,'right':b,'kind':kind,'purpose':purpose} for key,(a,b,kind,purpose) in PAIRS.items()},'permissions_granted':False,'production_validated':False}


def load(root):
    # Reconstruct the frozen approval/chunk lineage; verifies original 75 source file hashes.
    chunks=emb.load_chunks(root)
    folder=root/prep.PROPOSAL
    queue=prep.read_json(folder/'review_queue.json')
    idx=prep.validate_queue(queue,prep.read_json(folder/'summary.json'))
    candidates=prep.bind_candidates(idx,prep.read_json(folder/'eligible_candidates.json'))
    return select(queue,candidates,chunks)


def html(root, packet):
    h=lambda x:escape(str(x),quote=True)
    cards=[]
    for k,r in packet['records'].items():
        m=r['metadata']; p=m['locator']['pdf_page']; path=(root/m['source_path']).resolve()
        cards.append(f'''<section id="{k}"><h2>{k} · {h(m['ticker'])} · {h(m['metric'].replace('_',' '))}</h2><p class="number">{h(r['value'])} INR crore</p><p>{h(m['period_end'])} · {h(m['duration_months'])} months · {h(m['basis'])}</p><p><strong>Original row:</strong> {h(r['source_label'])}<br>Original value: {h(r['original_value'])} · {h(r['original_unit'])}<br>Scope: {h(m['operations_scope'])}<br>Version: {h(m['reporting_version'])}</p><p>{'Prior local retrieval only' if r['prior_chunk_id'] else 'Eligible, not reviewed or approved'}</p><p><a target="_blank" rel="noopener" href="{h(path.as_uri())}#page={p}">Open filing · PDF page {p}</a></p><small>{h(m['source_path'])}</small></section>''')
    pairs=[]
    for k,p in packet['pairs'].items():
        pairs.append(f'<li><strong>{k} — {h(p["purpose"])}</strong> · <a href="#{p["left"]}">{p["left"]}</a> + <a href="#{p["right"]}">{p["right"]}</a></li>')
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>FinLens comparison readiness</title><style>body{font:16px/1.6 system-ui,sans-serif;background:#f4f7f6;color:#17313a;max-width:980px;margin:40px auto;padding:0 24px}h1{font-size:32px;line-height:1.2}h2{font-size:20px}a{color:#075e50}section{border:1px solid #c9d8d4;border-radius:12px;background:white;padding:18px;margin:16px 0;overflow-wrap:anywhere}.number{font-size:24px;font-weight:650;color:#125b4b}.note{border-left:4px solid #ab812c;padding:12px 16px;background:white}small{color:#526a6d}</style><h1>FinLens · Comparison readiness review</h1><p class="note">Local owner review only. Values are candidates, not independently verified facts. No calculation, comparison or additional retrieval permission is granted by this report.</p><h2>Review four pairs</h2><ol>'''+''.join(pairs)+'''</ol><p>For each pair, inspect both original PDFs. Confirm exact label, original value and unit conversion, date, duration, consolidated basis, operating/reporting scope and original vs restated versions. For growth, compare the FY24 figure against the FY25 filing’s comparative column; hold if different or unclear. Check acquisitions/disposals, discontinued operations, policy changes and relevant notes. Cross-sector totals are arithmetic comparisons only, not a judgment of company quality. If a necessary detail is unclear, mark hold. Record the page/note evidence for your decision. Then run the review command in the terminal. Do not share this local report or raw candidate values publicly.</p>'''+''.join(cards)+'''<p>End of review · Step 38B.2</p></html>'''


def summary(packet, decisions=None):
    decisions=decisions or []
    return {'version':VERSION,'records':len(packet['records']),'prior_local_retrieval_records':sum(bool(r['prior_chunk_id']) for r in packet['records'].values()),'new_unapproved_records':sum(not r['prior_chunk_id'] for r in packet['records'].values()),'source_reports':len({r['metadata']['source_path'] for r in packet['records'].values()}),'pairs':len(packet['pairs']),'pair_decisions':{d['pair_id']:d['verdict'] for d in decisions},'ready_for_authorization_review':sum(d['verdict']=='source_and_scope_match_reported' for d in decisions),'pending_pairs':len(packet['pairs'])-len(decisions),'packet_sha256':prep.canonical_hash(packet),'permissions_granted':False,'comparison_authorized':False,'calculation_authorized':False,'production_validated':False,'raw_content_in_summary':False,'owner_review_not_independent':True,'model_calls':0}


def prepare(root):
    packet=load(root); out=root/OUT
    if out.exists():
        require(prep.canonical_hash(prep.read_json(out/'packet.json'))==prep.canonical_hash(packet),'Existing packet differs; preserve it.')
        require((out/'review.html').is_file(),'Review HTML missing; preserve existing directory and reconcile.')
        return summary(packet)
    temp=Path(tempfile.mkdtemp(prefix='.compare-review-',dir=out.parent))
    try:
        prep.write_json(temp/'packet.json',packet)
        (temp/'review.html').write_text(html(root,packet),encoding='utf-8')
        prep.write_json(temp/'summary.json',summary(packet))
        temp.rename(out)
    finally:
        if temp.exists(): shutil.rmtree(temp)
    return summary(packet)


def decision(pair_id, verdict, note):
    require(pair_id in PAIRS,'Unknown pair.')
    require(verdict in ('pass','hold'),'Type pass or hold.')
    require(isinstance(note,str) and 5<=len(note.strip())<=2000,'A specific source/scope note (5–2000 characters) is required.')
    return {'pair_id':pair_id,'verdict':'source_and_scope_match_reported' if verdict=='pass' else 'held_by_owner','note':note.strip(),'reviewer_type':'project_owner_self_review','reviewed_at_utc':datetime.now(timezone.utc).isoformat(),'permissions_granted':False}


def review(root):
    packet=load(root); out=root/OUT
    require(prep.canonical_hash(prep.read_json(out/'packet.json'))==prep.canonical_hash(packet),'Review packet differs from source snapshot.')
    # Separate immutable decision file per pair; resume without repeating accepted decisions.
    decisions=[]
    for k,p in packet['pairs'].items():
        path=out/f'{k}_decision.json'
        if path.exists():
            d=prep.read_json(path)
            require(d['packet_sha256']==prep.canonical_hash(packet) and d['pair_id']==k and d['permissions_granted'] is False and d['verdict'] in ('source_and_scope_match_reported','held_by_owner'), 'Existing decision mismatch.')
            decisions.append(d); print(f'{k}: already recorded ({d["verdict"]})'); continue
        print(f'\n{k}: {p["purpose"]} ({p["left"]}, {p["right"]})')
        print('Only pass if you personally checked both source filings, scope, units, periods, and version/restatement evidence. Otherwise hold.')
        v=input('Type pass / hold / quit: ').strip().lower()
        if v=='quit': break
        if v not in ('pass','hold'):
            print('Invalid choice; no decision recorded. Rerun --review to resume.'); break
        note=input('Source pages/notes and scope or hold reason: ').strip()
        if len(note)<5 or len(note)>2000:
            print('Specific note required; no decision recorded. Rerun --review to resume.'); break
        d={**decision(k,v,note),'packet_sha256':prep.canonical_hash(packet)}
        with path.open('x',encoding='utf-8') as f: json.dump(d,f,ensure_ascii=False,indent=2,allow_nan=False)
        decisions.append(d)
    # Include decisions from later pairs if any (normally none); no mutation of original summary.
    return summary(packet,decisions)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local-use-confirmed',action='store_true');p.add_argument('--review',action='store_true')
    args=p.parse_args()
    if not args.local_use_confirmed:p.error('Confirm local owner use.')
    os.umask(0o077);sys.addaudithook(emb.block_network)
    try:
        root=Path.cwd().resolve(); print(json.dumps(review(root) if args.review else prepare(root),indent=2))
    except (ValueError, KeyError, TypeError, OSError, EOFError) as exc: p.exit(1,f'STOP: {exc}\n')

if __name__=='__main__':main()
