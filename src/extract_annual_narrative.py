"""Extract source-bound annual narrative page candidates, not approved RAG evidence."""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from discover_annual_pages import (ROOT, NARRATIVE, STATEMENTS, classify, discover,
                                   index, recovery_pages, load_manifest, bound_raw, digest)

VERSION = 'annual-narrative-v1'
BAD_FLAGS = {'low_text_visual_review', 'possible_encoding_problem'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def select_pages(pages, hits):
    """Keep every narrative heading hit, plus one following page for context.

    This is a bounded discovery heuristic, not section-boundary identification.
    """
    chosen = defaultdict(set)
    n = len(pages)
    for hit in hits:
        if hit['category'] not in NARRATIVE or hit['toc_hint'] or hit['score'] < 3:
            continue
        p = hit['pdf_page']
        require(isinstance(p, int) and 1 <= p <= n, 'Invalid narrative page')
        chosen[p].add((hit['category'], 'heading_signal'))
        if p < n:
            chosen[p+1].add((hit['category'], 'next_page_context'))
    return dict(sorted(chosen.items()))


def choose_text(page, recovery):
    raw = page.get('text') or ''
    native = recovery.get('native') or {}
    ocr = recovery.get('ocr') or {}
    flagged = page.get('kind') != 'pdf_page' or bool(BAD_FLAGS & set(page.get('flags', [])))
    if not flagged and raw.strip():
        return raw, 'pdfplumber'
    if native.get('screen_pass') and (native.get('text') or '').strip():
        return native['text'], 'pdfium'
    if (ocr.get('text') or '').strip():
        return ocr['text'], 'ocr'
    return raw, 'pdfplumber_unrecovered'


def review_flags(text, method, page):
    flags = []
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    words = len(re.findall(r'\b[A-Za-z]{2,}\b', text))
    numeric_lines = sum(len(re.findall(r'(?<!\w)[(\-]?\d[\d,]*(?:\.\d+)?\)?(?!\w)', l)) >= 2 for l in lines)
    top = ' '.join(lines[:12]).lower()
    if words < 40: flags.append('low_prose_content')
    if '\ufffd' in text or re.search(r'\(cid:\d+\)', text): flags.append('encoding_artifact')
    if method == 'ocr': flags.append('ocr_requires_visual_review')
    if method == 'pdfplumber_unrecovered': flags.append('unrecovered_text')
    if method == 'pdfium': flags.append('recovered_native_requires_review')
    if re.search(r'\b(?:table of contents|index to financial statements)\b', top) or re.match(r'^contents\b', top) or sum(bool(re.search(r'\.{3,}\s*\d+\s*$', l)) for l in lines) >= 3:
        flags.append('possible_contents_page')
    if any(h['category'] in STATEMENTS and h['heading_near_top'] and h['numeric_row_signals'] >= 5 for h in classify(text)) or (lines and numeric_lines / len(lines) >= .35):
        flags.append('mixed_or_table_heavy_page')
    if page.get('kind') != 'pdf_page': flags.append('raw_page_error')
    return flags


def extract_report(record, pages, recovery, hits):
    chosen = select_pages(pages, hits)
    output = []
    for p, reasons in chosen.items():
        page = pages[p-1]
        text, method = choose_text(page, recovery.get(p, {}))
        flags = review_flags(text, method, page)
        # Do not silently drop non-prose or OCR pages: preserve for review.
        status = 'quarantined_pending_review' if flags else 'prose_candidate_pending_review'
        text_hash = hashlib.sha256(text.encode('utf-8')).hexdigest()
        key = f'{VERSION}|{record["slot_id"]}|{record["source_sha256"]}|{p}|{method}|{text_hash}'
        output.append({'version':VERSION, 'candidate_id':hashlib.sha256(key.encode()).hexdigest(),
                       'slot_id':record['slot_id'], 'source_path':record['source_path'],
                       'source_sha256':record['source_sha256'], 'raw_sha256':record['raw_sha256'],
                       'pdf_page':p, 'text_method':method, 'text_sha256':text_hash,
                       'category_hints':sorted({a for a,b in reasons}),
                       'selection_reasons':[{'category':a,'reason':b} for a,b in sorted(reasons)],
                       'raw_flags':page.get('flags', []), 'review_flags':flags,
                       'status':status, 'characters':len(text), 'text':text,
                       'approved_for_ingestion':False, 'verified_facts':0})
    return output


def write_json(path, value):
    tmp = path.with_suffix(path.suffix + '.part')
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    tmp.replace(path)


def run(root):
    base = root/'data/processed/extraction'
    discovery = base/'annual_discovery_v1'
    rows = [r for r in load_manifest(root/'data/corpus_manifest_p0_v1.csv') if r['Period']=='FY']
    slots = {r['Slot ID'] for r in rows}
    queue = index(json.loads((discovery/'review_queue.json').read_text()))
    raw = index([e for e in json.loads((base/'corpus_raw_v1/manifest_all.json').read_text()) if e['format']=='pdf'])
    geo = index(json.loads((base/'pdf_rows_v1/manifest_annual.json').read_text()))
    recdir = base/'pdf_recovery_corpus_v1/with_ocr'
    rec = index(json.loads((recdir/'manifest.json').read_text()))
    require(set(queue)==slots==set(geo) and len(rows)==15, 'Annual discovery/geometry slot coverage mismatch')
    all_candidates=[]; errors=[]; report_counts=[]
    for row in rows:
        slot=row['Slot ID']
        try:
            r=queue[slot]; raw_entry=raw[slot]; g=geo[slot]
            path,pages=bound_raw(root,row,raw_entry)
            require(r['source_path']==str(path.relative_to(root)) and r['source_sha256']==raw_entry['sha256'] and r['raw_sha256']==raw_entry['output_sha256'] and r['pages']==len(pages), 'Discovery source or raw binding mismatch')
            require(g['status']=='processed_pending_review' and g['source_sha256']==raw_entry['sha256'] and g['raw_sha256']==raw_entry['output_sha256'] and g['counts']['pages']==len(pages), 'Geometry provenance mismatch')
            gp=(root/g['output']).resolve()
            require(gp.parent==(base/'pdf_rows_v1').resolve() and digest(gp)==g['output_sha256'], 'Geometry output checksum mismatch')
            recovery=recovery_pages(root,rec.get(slot),raw_entry,recdir,g,len(pages))
            required={p['pdf_page'] for p in pages if BAD_FLAGS & set(p.get('flags', []))}
            require(required<=set(recovery), 'Missing flagged-page recovery')
            ranked,hits,flagged=discover(pages,recovery)
            require(ranked==r['review_candidates'] and flagged==r['flagged_pages'] and len(recovery)==r['recovered_pages'], 'Discovery output is stale; refresh discovery')
            candidates=extract_report(r,pages,recovery,hits)
            all_candidates.extend(candidates)
            report_counts.append({'slot_id':slot,'source_sha256':r['source_sha256'],'pages':len(pages),'selected_pages':len(candidates),'statuses':dict(Counter(c['status'] for c in candidates))})
            print(slot, 'selected',len(candidates),'pages',flush=True)
        except (OSError,ValueError,TypeError,KeyError,IndexError) as exc:
            errors.append({'slot_id':slot,'error':str(exc)})
            print(slot,'ERROR',exc,flush=True)
    # Fail closed for a partial corpus, with a diagnostic summary only.
    if errors: all_candidates=[]
    summary={'version':VERSION,'expected_reports':len(rows),'reports_processed':len(report_counts),
             'source_files_hash_checked':len(report_counts),'pages_screened':sum(r['pages'] for r in report_counts),
             'selected_unique_pages':len(all_candidates),'statuses':dict(Counter(c['status'] for c in all_candidates)),
             'by_method':dict(Counter(c['text_method'] for c in all_candidates)),
             'category_page_counts':dict(Counter(k for c in all_candidates for k in c['category_hints'])),
             'review_flag_counts':dict(Counter(k for c in all_candidates for k in c['review_flags'])),
             'reports':report_counts,'errors':errors,'verified_facts':0,'approved_for_ingestion':0,
             'cloud_ingestion_allowed':False,'network_calls':0}
    out=base/'annual_narrative_v1';out.mkdir(parents=True,exist_ok=True)
    # Full extracted prose stays local; review queue is metadata-only.
    write_json(out/'narrative_candidates.json',all_candidates)
    write_json(out/'review_queue.json',[{k:v for k,v in c.items() if k!='text'} for c in all_candidates])
    write_json(out/'summary.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='reports'},indent=2)); print('Output:',out.relative_to(root));return summary


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable terms permit local processing')
    if run(a.root.resolve())['errors']:raise SystemExit(1)

if __name__=='__main__':main()
