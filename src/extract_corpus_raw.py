"""Local raw extraction/routing pass; no verified facts, embeddings, or network."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from audit_corpus_inventory import ROOT, TICKERS, load_manifest, expected_path

VERSION = 'raw-corpus-v1'
FINANCIAL = re.compile(r'financial (?:results|statements)|balance sheet|statement of (?:profit|cash flows?|changes in equity)|revenue from operations|total income|profit (?:before|after) tax|segment (?:revenue|results|information)|earnings per share', re.I)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def route_page(text, image_count=0):
    flags = []
    if len(re.sub(r'\s', '', text)) < 40:
        flags.append('low_text_visual_review')
    if '\ufffd' in text or re.search(r'\(cid:\d+\)', text):
        flags.append('possible_encoding_problem')
    if FINANCIAL.search(text):
        flags.append('financial_statement_candidate')
    if image_count:
        flags.append('contains_images')
    return flags


def jobs(root, rows, company=None):
    for row in rows:
        if company and row['Ticker'] != company:
            continue
        pdf = expected_path(root, row)
        yield row, pdf
        if row['Ticker'] == 'HINDUNILVR' and row['Period'] != 'FY':
            yield row, pdf.parent.parent / 'quarterly_results_excel' / (row['Slot ID'] + '.xlsx')


def emit(stream, record):
    stream.write(json.dumps(record, ensure_ascii=False, default=str) + '\n')


def extract_pdf(path, stream):
    import pdfplumber
    counts = Counter()
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            counts['pages'] += 1
            try:
                text = page.extract_text() or ''
                flags = route_page(text, len(page.images))
                emit(stream, {'kind':'pdf_page', 'pdf_page':page.page_number,
                              'width_pt':page.width, 'height_pt':page.height,
                              'text':text, 'flags':flags, 'status':'pending_review'})
                counts.update(flags)
            except Exception as exc:
                counts['page_errors'] += 1
                emit(stream, {'kind':'pdf_page_error', 'pdf_page':page.page_number,
                              'error':str(exc), 'status':'pending_review'})
            finally:
                page.close()
    return dict(counts)


def sheet_basis(name):
    if re.search(r'\bconsolidated\b', name, re.I): return 'consolidated_candidate'
    if re.search(r'\bstandalone\b', name, re.I): return 'standalone_candidate'
    return 'unknown'


def extract_workbook(path, stream):
    from openpyxl import load_workbook
    counts = Counter()
    # Formula workbook preserves merged ranges and formulas; second copy reads cached values.
    wb = load_workbook(path, data_only=False, keep_links=False)
    cached = None
    try:
        cached = load_workbook(path, data_only=True, keep_links=False)
        for ws in wb.worksheets:
            counts['worksheets'] += 1
            if ws.max_row * ws.max_column > 1_000_000:
                raise ValueError(f'Sheet extent exceeds safety limit: {ws.title}')
            emit(stream, {'kind':'worksheet', 'sheet':ws.title, 'basis':sheet_basis(ws.title),
                          'merged_ranges':[str(r) for r in ws.merged_cells.ranges],
                          'max_row':ws.max_row, 'max_column':ws.max_column,
                          'status':'pending_review'})
            for row in ws.iter_rows():
                cells=[]
                for c in row:
                    if c.value is None: continue
                    item={'cell':c.coordinate,'value':c.value,'data_type':c.data_type,'number_format':c.number_format}
                    if c.data_type == 'f':
                        item['cached_value'] = cached[ws.title][c.coordinate].value
                        counts['formula_cells'] += 1
                        if item['cached_value'] is None: counts['formula_cache_missing'] += 1
                    cells.append(item)
                if cells:
                    counts['nonempty_rows'] += 1
                    counts['nonempty_cells'] += len(cells)
                    emit(stream, {'kind':'worksheet_row','sheet':ws.title,'row':row[0].row if hasattr(row[0],'row') else int(re.search(r'\d+',cells[0]['cell']).group()), 'cells':cells,'status':'pending_review'})
    finally:
        wb.close()
        if cached is not None: cached.close()
    return dict(counts)


def extract_one(root, row, path, out):
    name = row['Slot ID'] + '_' + path.suffix[1:]
    result = {'slot_id':row['Slot ID'], 'ticker':row['Ticker'], 'format':path.suffix[1:],
              'path':str(path.relative_to(root)), 'identity_review':'pending', 'rights_review':'pending'}
    if not path.is_file(): return dict(result, status='missing')
    sha = digest(path)
    result['sha256'] = sha
    target = out / (name + '_' + sha[:16] + '.jsonl')
    meta = target.with_suffix('.meta.json')
    if target.is_file() and meta.is_file():
        try:
            old = json.loads(meta.read_text())
            if old['version']==VERSION and old['sha256']==sha and old['status']=='extracted_pending_review' and old['output_sha256']==digest(target):
                return dict(old, reused=True)
        except (ValueError, KeyError, OSError): pass
    tmp = target.with_suffix('.part')
    try:
        with tmp.open('w', encoding='utf-8') as stream:
            emit(stream, {'kind':'source','version':VERSION, **result,
                          'expected_fy':row['FY'],'expected_period':row['Period'],'expected_period_end':row['Period end'],
                          'approved_for_ingestion':False})
            counts = extract_pdf(path,stream) if path.suffix=='.pdf' else extract_workbook(path,stream)
        if digest(path)!=sha: raise ValueError('Source changed during extraction')
        tmp.replace(target)
        result.update(version=VERSION, status='partial_pending_review' if counts.get('page_errors') else 'extracted_pending_review', counts=counts,
                      output=str(target.relative_to(root)),output_sha256=digest(target),reused=False)
        meta.write_text(json.dumps(result,indent=2)+'\n')
    except Exception as exc:
        tmp.unlink(missing_ok=True)
        result.update(status='error',error=str(exc))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--company',choices=TICKERS)
    p.add_argument('--local-use-confirmed',action='store_true',help='Confirm applicable source terms permit this local extraction; no rights clearance implied')
    a=p.parse_args()
    if not a.local_use_confirmed: p.error('Review applicable source terms and confirm permitted local extraction with --local-use-confirmed')
    root=a.root.resolve(); rows=load_manifest(root/'data/corpus_manifest_p0_v1.csv')
    out=root/'data/processed/extraction/corpus_raw_v1';out.mkdir(parents=True,exist_ok=True)
    results=[]
    for row,path in jobs(root,rows,a.company):
        try: rec=extract_one(root,row,path,out)
        except Exception as exc: rec={'slot_id':row['Slot ID'],'format':path.suffix[1:],'status':'error','error':str(exc)}
        results.append(rec)
        print(rec['status'],path.name,rec.get('counts',{}), 'reused' if rec.get('reused') else '',rec.get('error',''),flush=True)
    summary={'version':VERSION,'scope':a.company or 'all','expected_sources':len(results),
             'by_format':dict(Counter(r['format'] for r in results)),
             'status':dict(Counter(r['status'] for r in results)), 'counts':{},
             'verified_facts':0,'identity_verified':0,'rights_cleared':0,'cloud_ingestion_allowed':False,'network_calls':0}
    totals=Counter()
    for r in results: totals.update(r.get('counts',{}))
    summary['counts']=dict(totals)
    tag=a.company or 'all'
    (out/f'manifest_{tag}.json').write_text(json.dumps(results,indent=2)+'\n')
    (out/f'summary_{tag}.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2)); print('Output:',out.relative_to(root))

if __name__=='__main__': main()
