"""Geometry-based PDF row candidates; not validated financial tables or facts."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import pdfplumber
from audit_corpus_inventory import ROOT, TICKERS, load_manifest, expected_path
from extract_corpus_raw import digest, emit

VERSION = 'pdf-row-candidates-v1'
NUMBER = re.compile(r'(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?')


def token_kind(text):
    s = text.strip().replace('−', '-')
    if s in ('-', '–', '—'): return 'dash_uninterpreted'
    if s.startswith('(') and s.endswith(')'): s = s[1:-1]
    elif s.startswith(('-', '+')): s = s[1:]
    if NUMBER.fullmatch(s): return 'number_candidate'
    if re.search(r'\d', s): return 'mixed_or_unparsed'
    return 'text'


def bbox(w):
    return [round(float(w[k]), 3) for k in ('x0', 'top', 'x1', 'bottom')]


def group_rows(words, tolerance=3):
    """Group by vertical midpoint against fixed first-word anchor; never join numeric fragments."""
    groups = []
    for w in sorted(words, key=lambda x: ((x['top']+x['bottom'])/2, x['x0'])):
        y = (w['top'] + w['bottom']) / 2
        if not groups or y-groups[-1][0] > tolerance:
            groups.append((y, [w]))
        else:
            groups[-1][1].append(w)
    rows = []
    for _, group in groups:
        group.sort(key=lambda w:w['x0'])
        tokens = [{'text':w['text'], 'bbox_pt':bbox(w), 'kind':token_kind(w['text'])} for w in group]
        numeric = [i for i,t in enumerate(tokens) if t['kind']=='number_candidate']
        flags = []
        for a,b in zip(tokens, tokens[1:]):
            if a['kind']==b['kind']=='number_candidate' and -1 <= b['bbox_pt'][0]-a['bbox_pt'][2] <= 3:
                flags.append('adjacent_numeric_fragments_review')
        if any(t['kind']=='mixed_or_unparsed' for t in tokens): flags.append('mixed_tokens_review')
        if any(t['kind']=='dash_uninterpreted' for t in tokens): flags.append('dash_semantics_review')
        label_like=any(re.search(r'[A-Za-z]{2}',t['text']) for t in tokens)
        candidate=len(numeric)>=2 and label_like
        rows.append({'row_index':len(rows)+1,'raw_line':' '.join(t['text'] for t in tokens),
                     'bbox_pt':[min(t['bbox_pt'][0] for t in tokens),min(t['bbox_pt'][1] for t in tokens),max(t['bbox_pt'][2] for t in tokens),max(t['bbox_pt'][3] for t in tokens)],
                     'tokens':tokens,'number_token_indices':numeric,'numeric_row_candidate':candidate,
                     'flags':sorted(set(flags)), 'status':'pending_review'})
    return rows


def route(rec):
    flags=set(rec.get('flags',[]))
    if rec['kind']!='pdf_page': return 'raw_page_error_review'
    if 'low_text_visual_review' in flags: return 'low_text_review'
    if 'possible_encoding_problem' in flags: return 'encoding_review'
    if 'financial_statement_candidate' not in flags: return 'not_selected_by_screening'
    return 'extract_geometry'


def extract_page(page, rec):
    action=route(rec)
    result={'kind':'pdf_page_rows','pdf_page':rec['pdf_page'],'raw_flags':rec.get('flags',[]),
            'route':action,'status':'pending_review','rows':[]}
    if action=='extract_geometry':
        result['rows']=group_rows(page.extract_words(x_tolerance=1,y_tolerance=2))
    return result


def bound_raw(root, row, entry):
    path=expected_path(root,row)
    if entry['status']!='extracted_pending_review' or entry['format']!='pdf' or entry['slot_id']!=row['Slot ID']:
        raise ValueError('Raw manifest entry is not a successful matching PDF')
    if entry['path']!=str(path.relative_to(root)) or digest(path)!=entry['sha256']:
        raise ValueError('Source path or checksum changed; rerun raw extraction')
    raw_dir=root/'data/processed/extraction/corpus_raw_v1'
    raw=(root/entry['output']).resolve()
    if raw.parent!=raw_dir.resolve() or digest(raw)!=entry['output_sha256']:
        raise ValueError('Raw extraction checksum or location mismatch')
    with raw.open(encoding='utf-8') as f:
        header=json.loads(next(f))
        if header.get('kind')!='source' or header.get('slot_id')!=row['Slot ID'] or header.get('sha256')!=entry['sha256'] or header.get('version')!='raw-corpus-v1':
            raise ValueError('Raw extraction header mismatch')
        pages=[json.loads(line) for line in f]
    if [p['pdf_page'] for p in pages]!=list(range(1,entry['counts']['pages']+1)):
        raise ValueError('Incomplete or duplicate page records')
    return path,pages


def extract_document(root,row,entry,out):
    slot=row['Slot ID']; path,pages=bound_raw(root,row,entry)
    target=out/f'{slot}_{entry["sha256"][:16]}.jsonl'; meta=target.with_suffix('.meta.json')
    keys={'version':VERSION,'slot_id':slot,'source_sha256':entry['sha256'],'raw_sha256':entry['output_sha256'],'pdfplumber_version':pdfplumber.__version__}
    if target.exists() and meta.exists():
        try:
            old=json.loads(meta.read_text())
            if all(old.get(k)==v for k,v in keys.items()) and old['status']=='processed_pending_review' and old['output_sha256']==digest(target):
                return dict(old,reused=True)
        except (OSError,ValueError,KeyError): pass
    counts=Counter();tmp=target.with_suffix('.part')
    try:
        with pdfplumber.open(path) as pdf,tmp.open('w',encoding='utf-8') as stream:
            if len(pdf.pages)!=len(pages): raise ValueError('PDF page count mismatch')
            emit(stream,{'kind':'source',**keys,'source_path':str(path.relative_to(root)), 'verified_facts':0,'approved_for_ingestion':False})
            for page,rec in zip(pdf.pages,pages):
                counts['pages']+=1
                try:
                    p=extract_page(page,rec)
                    counts[p['route']]+=1
                    counts['geometry_rows']+=len(p['rows'])
                    counts['numeric_row_candidates']+=sum(r['numeric_row_candidate'] for r in p['rows'])
                    counts['flagged_numeric_rows']+=sum(r['numeric_row_candidate'] and bool(r['flags']) for r in p['rows'])
                    emit(stream,p)
                except Exception as exc:
                    counts['page_errors']+=1
                    emit(stream,{'kind':'pdf_page_error','pdf_page':page.page_number,'error':str(exc),'status':'pending_review'})
                finally: page.close()
        if digest(path)!=entry['sha256']: raise ValueError('Source changed during extraction')
        tmp.replace(target)
        result={**keys,'status':'partial_pending_review' if counts['page_errors'] else 'processed_pending_review','counts':dict(counts),'output':str(target.relative_to(root)),'output_sha256':digest(target),'reused':False}
        meta.write_text(json.dumps(result,indent=2)+'\n')
        return result
    finally: tmp.unlink(missing_ok=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--scope',choices=['quarterly','annual','all'],default='quarterly')
    p.add_argument('--company',choices=TICKERS)
    p.add_argument('--local-use-confirmed',action='store_true')
    a=p.parse_args()
    if not a.local_use_confirmed: p.error('Confirm applicable terms permit this local processing')
    root=a.root.resolve();rows=load_manifest(root/'data/corpus_manifest_p0_v1.csv')
    manifest=json.loads((root/'data/processed/extraction/corpus_raw_v1/manifest_all.json').read_text())
    pdf_entries=[e for e in manifest if e['format']=='pdf']; entries={e['slot_id']:e for e in pdf_entries}
    if len(pdf_entries)!=75 or set(entries)!={r['Slot ID'] for r in rows}: p.error('Expected complete 75-PDF raw manifest')
    out=root/'data/processed/extraction/pdf_rows_v1';out.mkdir(parents=True,exist_ok=True)
    results=[]
    for row in rows:
        if a.company and row['Ticker']!=a.company: continue
        if a.scope=='quarterly' and row['Period']=='FY' or a.scope=='annual' and row['Period']!='FY': continue
        slot=row['Slot ID']
        try: r=extract_document(root,row,entries[slot],out)
        except Exception as exc: r={'slot_id':slot,'status':'error','error':str(exc)}
        results.append(r); print(slot,r['status'],r.get('counts',{}),r.get('error',''),flush=True)
    counts=Counter()
    for r in results: counts.update(r.get('counts',{}))
    tag=a.scope+('_'+a.company if a.company else '')
    summary={'version':VERSION,'scope':tag,'documents':len(results),'status':dict(Counter(r['status'] for r in results)),'counts':dict(counts),'verified_facts':0,'identity_verified':0,'rights_cleared':0,'cloud_ingestion_allowed':False,'network_calls':0}
    (out/f'manifest_{tag}.json').write_text(json.dumps(results,indent=2)+'\n')
    (out/f'summary_{tag}.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2)); print('Output:',out.relative_to(root))

if __name__=='__main__': main()
