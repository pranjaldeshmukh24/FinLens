"""Recover flagged PDF pages locally; compare cached OCR methods without choosing by gold labels.
All outputs are review candidates, never approved financial facts.
"""
import argparse
import json
import re
import shutil
import subprocess
from collections import Counter
from importlib.metadata import version
from pathlib import Path

from audit_corpus_inventory import ROOT, load_manifest, expected_path
from extract_corpus_raw import digest, emit
from recover_pdf_pilot import read_bound, recover_page, ocr_page, text_screen
from benchmark_ocr_cells import CONFIGS, anchors, PILOT_SHA

VERSION = 'pdf-recovery-corpus-v1'
FLAGGED = {'low_text_review', 'encoding_review'}
KNOWN_MISS = ('MARUTI-2024-25-Q4-QR', 5)


def strict_integer(tokens):
    """Same positive integer grammar as the prior benchmark; no punctuation repair."""
    tokens = [t for t in tokens if t.strip() not in ('|', '¦')]
    if len(tokens) == 1 and re.fullmatch(r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)', tokens[0]):
        return int(tokens[0].replace(',', ''))
    return None


def merge_readings(whole, cropped):
    a, b = strict_integer(whole), strict_integer(cropped)
    if a is not None and b is not None and a != b:
        return {'value': None, 'decision': 'conflicting_values_review'}
    if a is None and b is None:
        return {'value': None, 'decision': 'no_strict_value_review'}
    return {'value': a if a is not None else b,
            'decision': 'both_agree' if a is not None and b is not None else ('whole_page_only' if a is not None else 'cropped_only')}


def benchmark(path):
    data = json.loads(path.read_text())
    refs = {r['id']: r for cfg in CONFIGS for r in anchors(cfg)}
    if (data.get('version') != 'ocr-cell-benchmark-v1' or data.get('pilot_sha256') != PILOT_SHA
            or data.get('development_only') is not True or data.get('manual_cell_regions') is not True):
        raise ValueError('Unexpected benchmark version or provenance')
    actual = data['results']
    if len(actual) != len(refs) or set(r['id'] for r in actual) != set(refs):
        raise ValueError('Missing or duplicated benchmark cells')
    hashes = {(c['slot_id'], c['pdf_page']):c['source_sha256'] for c in CONFIGS}
    if len(data['pages']) != len(hashes) or {(p['slot_id'], p['pdf_page']):p['source_sha256'] for p in data['pages']} != hashes:
        raise ValueError('Benchmark source provenance mismatch')
    results = []
    for r in actual:
        ref = refs[r['id']]
        if any(r.get(k) != v for k,v in ref.items()):
            raise ValueError('Benchmark reference mismatch: ' + r['id'])
        # Only the two recognized token streams are inputs to the merge. Gold is used afterward.
        merged = merge_readings(r['whole_page']['tokens'], r['cropped_cells']['tokens'])
        results.append({'id': r['id'], 'expected': ref['expected'], 'whole_page': r['whole_page'],
                        'cropped_cells': r['cropped_cells'], 'combined': merged,
                        'exact_match': merged['value'] == ref['expected']})
    counts = Counter(r['combined']['decision'] for r in results)
    exact = sum(r['exact_match'] for r in results)
    wrong = sum(r['combined']['value'] is not None and not r['exact_match'] for r in results)
    return {'version': 'ocr-merge-development-v1', 'input_sha256': digest(path), 'development_only': True,
            'manual_cell_regions': True, 'cells': len(results), 'exact_matches': exact,
            'exact_match_rate': exact/len(results), 'wrong_values': wrong,
            'unresolved': len(results)-exact-wrong, 'decisions': dict(counts), 'results':results,
            'verified_facts': 0, 'cloud_ingestion_allowed': False, 'network_calls': 0}


def select_pages(routes):
    selected = {}
    for slot, pages in routes.items():
        selected[slot] = {n:r for n,r in sorted(pages.items()) if r in FLAGGED}
    # Known prior false negative from the Maruti pilot; not a claim of exhaustive screening recall.
    slot, num = KNOWN_MISS
    if routes.get(slot, {}).get(num) == 'not_selected_by_screening':
        selected[slot][num] = 'known_screening_miss_review'
    return {slot:dict(sorted(pages.items())) for slot,pages in selected.items() if pages}


def recover_candidate(page, route, exe):
    result = recover_page(page, route, exe)
    # The known missed page is worth inspecting with both methods even if the native screen passes.
    # No automatic fallback choice of numerical values at scale, because cell alignment is unvalidated.
    if exe and route == 'known_screening_miss_review' and result['ocr'] is None and not result.get('ocr_error'):
        import time
        start = time.perf_counter()
        try:
            alt = ocr_page(page, exe)
            alt['screen'] = text_screen(alt['text'])
            alt['seconds'] = round(time.perf_counter()-start, 4)
            result['ocr'] = alt
            result['ocr_requested_for_known_miss'] = True
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            result['ocr_error'] = str(exc)
    return result


def cache_valid(meta, keys, target):
    return (target.is_file() and all(meta.get(k) == v for k,v in keys.items())
            and meta.get('status') == 'processed_pending_review'
            and meta.get('output_sha256') == digest(target))


def summarize_page(r, counts):
    counts['pages'] += 1
    counts[r['route']] += 1
    if r.get('page_error'):
        counts['page_errors'] += 1
        return
    counts['native_screen_pass' if r['native']['screen_pass'] else 'native_screen_fail'] += 1
    if r.get('ocr_needed'): counts['ocr_needed'] += 1
    if r.get('ocr_requested_for_known_miss'): counts['ocr_requested_for_known_miss'] += 1
    if r.get('ocr') is not None:
        counts['ocr_completed'] += 1
        counts['ocr_words'] += r['ocr']['word_count']
        counts['ocr_low_confidence_words'] += r['ocr']['low_confidence_words']
    elif r.get('ocr_needed') and not r.get('ocr_error'):
        counts['ocr_not_run'] += 1
    if r.get('ocr_error'): counts['ocr_errors'] += 1


def write_json(path, data):
    tmp = path.with_suffix(path.suffix+'.part')
    tmp.write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8')
    tmp.replace(path)


def recover_document(root, row, entry, selection, out, exe, versions):
    import pypdfium2 as pdfium
    slot = row['Slot ID']; source = expected_path(root, row)
    sha = entry['source_sha256']
    if digest(source) != sha: raise ValueError('Source checksum mismatch')
    keys = {'version': VERSION, 'slot_id': slot, 'source_sha256': sha,
            'geometry_sha256': entry['output_sha256'], 'versions': versions,
            'selection': [{'pdf_page':n, 'route':r} for n,r in selection.items()]}
    target = out/f'{slot}_{sha[:16]}.jsonl'; meta_path = target.with_suffix('.meta.json')
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text())
            if cache_valid(meta, keys, target): return dict(meta, reused=True)
        except (OSError, ValueError, KeyError): pass
    counts = Counter(); tmp = target.with_suffix('.part'); doc = pdfium.PdfDocument(source)
    try:
        if len(doc) != entry['counts']['pages']: raise ValueError('Page count changed')
        with tmp.open('w', encoding='utf-8') as stream:
            emit(stream, {'kind':'source', **keys, 'source_path':str(source.relative_to(root)),
                          'verified_facts':0, 'cloud_ingestion_allowed':False})
            for num, route in selection.items():
                page = None
                try:
                    page = doc[num-1]
                    result = recover_candidate(page, route, exe)
                except Exception as exc:
                    result = {'route':route,'status':'pending_visual_validation','page_error':str(exc),'verified_facts':0}
                finally:
                    if page is not None: page.close()
                result.update(kind='recovered_page',slot_id=slot,pdf_page=num,source_sha256=sha,geometry_sha256=entry['output_sha256'])
                summarize_page(result, counts); emit(stream,result)
        if digest(source)!=sha: raise ValueError('Source changed during recovery')
        tmp.replace(target)
        meta = {**keys,'status':'partial_pending_review' if counts['page_errors'] or counts['ocr_errors'] else 'processed_pending_review',
                'counts':dict(counts),'output':str(target.relative_to(root)),'output_sha256':digest(target),'reused':False}
        write_json(meta_path,meta); return meta
    finally:
        doc.close(); tmp.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--local-use-confirmed',action='store_true')
    p.add_argument('--ocr',action='store_true',help='Use local Tesseract if native screen fails, plus known missed page')
    p.add_argument('--benchmark-only',action='store_true',help='Compare cached whole-page/cropped readings without rerunning OCR')
    a = p.parse_args()
    if not a.local_use_confirmed: p.error('Confirm applicable terms permit local processing')
    root = a.root.resolve()
    out = root/'data/processed/extraction/pdf_recovery_corpus_v1'; out.mkdir(parents=True,exist_ok=True)
    b = benchmark(root/'data/processed/extraction/ocr_cell_benchmark_v1/with_crops.json')
    write_json(out/'ocr_merge_development.json',b)
    print('Cached OCR benchmark:',json.dumps({k:v for k,v in b.items() if k!='results'}),flush=True)
    if a.benchmark_only: return
    exe = shutil.which('tesseract') if a.ocr else None
    if a.ocr and not exe: p.error('Tesseract not found')
    versions = {'pdfium':version('pypdfium2'),'tesseract':subprocess.run([exe,'--version'],capture_output=True,text=True,timeout=10,check=True).stdout.splitlines()[0] if exe else None}
    rows = {r['Slot ID']:r for r in load_manifest(root/'data/corpus_manifest_p0_v1.csv')}
    entries,routes = read_bound(root,rows); selection=select_pages(routes)
    mode = 'with_ocr' if exe else 'native_only'; mode_out = out/mode; mode_out.mkdir(exist_ok=True)
    results=[]
    for slot, pages in selection.items():
        try: r=recover_document(root,rows[slot],entries[slot],pages,mode_out,exe,versions)
        except Exception as exc: r={'slot_id':slot,'status':'error','error':str(exc)}
        results.append(r); print(slot,r['status'],r.get('counts',{}),r.get('error',''),flush=True)
    counts=Counter()
    for r in results: counts.update(r.get('counts',{}))
    summary={'version':VERSION,'mode':mode,'versions':versions,'documents':len(selection),
             'selected_pages':sum(len(v) for v in selection.values()),'status':dict(Counter(r['status'] for r in results)),
             'counts':dict(counts),'unprocessed_selected_pages':sum(len(v) for v in selection.values())-counts['pages'],
             'verified_facts':0,'identity_verified':0,'rights_cleared':0,'cloud_ingestion_allowed':False,'network_calls':0}
    write_json(mode_out/'manifest.json',results);write_json(mode_out/'summary.json',summary)
    print(json.dumps(summary,indent=2));print('Output:',mode_out.relative_to(root))


if __name__=='__main__': main()
