"""Import manually downloaded files by exact slot filename; never fetch URLs."""
import argparse
import json
import shutil
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from audit_corpus_inventory import load_manifest, expected_path, inspect_pdf

ROOT = Path(__file__).resolve().parents[1]
COMPANIES = ('RELIANCE', 'MARUTI', 'HINDUNILVR')

def jobs(root, rows, company, include_excel):
    for row in rows:
        if row['Ticker'] not in COMPANIES or (company and row['Ticker'] != company):
            continue
        dest = expected_path(root, row)
        yield row, dest
        if include_excel and row['Ticker'] == 'HINDUNILVR' and row['Period'] != 'FY':
            yield row, dest.parent.parent / 'quarterly_results_excel' / (row['Slot ID'] + '.xlsx')

def inspect(path, suffix):
    if suffix == '.pdf':
        sha, pages, size = inspect_pdf(path)
        return {'sha256':sha, 'pages':pages, 'bytes':size}
    from openpyxl import load_workbook
    with path.open('rb') as f:
        sha=hashlib.file_digest(f,'sha256').hexdigest()
    with path.open('rb') as f:
        wb=load_workbook(f, read_only=True, data_only=True)
        try:
            if not wb.sheetnames: raise ValueError('No worksheets')
            return {'sha256':sha,'worksheets':len(wb.sheetnames),'bytes':path.stat().st_size}
        finally: wb.close()

def import_one(stage, dest, apply=False):
    src=stage/dest.name
    if dest.exists(): return {'status':'existing_not_overwritten'}
    if not src.is_file(): return {'status':'missing_staged_file'}
    meta=inspect(src,dest.suffix)
    if not apply: return {'status':'ready_to_import',**meta}
    dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_name(dest.name+'.import.part')
    with tmp.open('xb') as f:
        try:
            with src.open('rb') as original: shutil.copyfileobj(original,f)
        except Exception:
            tmp.unlink(missing_ok=True); raise
    try:
        if inspect(tmp,dest.suffix)['sha256'] != meta['sha256']: raise ValueError('Copy checksum mismatch')
        dest.hardlink_to(tmp)
        return {'status':'imported_readable',**meta}
    finally: tmp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',type=Path,default=Path.home()/'Downloads'/'FinLens_Remaining')
    p.add_argument('--company',choices=COMPANIES)
    p.add_argument('--include-excel',action='store_true')
    p.add_argument('--apply',action='store_true')
    a=p.parse_args(); stage=a.stage.expanduser().resolve()
    if not stage.is_dir(): p.error(f'Staging folder missing: {stage}')
    rows=load_manifest(ROOT/'data/corpus_manifest_p0_v1.csv'); entries=[]
    for row,dest in jobs(ROOT,rows,a.company,a.include_excel):
        rec={'slot_id':row['Slot ID'],'path':str(dest.relative_to(ROOT)), 'format':dest.suffix[1:], 'staged_filename':dest.name,'actual_download_url':None,'identity_review':'pending','rights_cleared':False}
        try: rec.update(import_one(stage,dest,a.apply))
        except Exception as exc: rec.update(status='error',error=str(exc))
        entries.append(rec); print(rec['status'],dest.name,rec.get('error',''))
    if a.apply:
        out=ROOT/'data/processed/acquisition';out.mkdir(parents=True,exist_ok=True)
        log=out/('remaining_browser_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
        log.write_text(json.dumps({'entries':entries,'network_calls':0,'identity_verified':0,'rights_cleared':0,'cloud_ingestion_allowed':False},indent=2)+'\n');print('Log:',log.relative_to(ROOT))
    else: print('Dry run. No imports.')

if __name__=='__main__': main()
