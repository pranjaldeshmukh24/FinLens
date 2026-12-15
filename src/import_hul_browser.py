"""Import explicitly named browser downloads from a staging folder; no network access."""
import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from audit_corpus_inventory import load_manifest, expected_path
from download_hul_reports import inspect_file, heading_for, QUARTERS, ARCHIVES, ANNUALS

ROOT = Path(__file__).resolve().parents[1]

def jobs(root, rows, include_excel=False):
    for row in rows:
        if row['Ticker'] != 'HINDUNILVR':
            continue
        pdf = expected_path(root, row)
        yield row, 'pdf', pdf
        if include_excel and row['Period'] != 'FY':
            yield row, 'xlsx', pdf.parent.parent/'quarterly_results_excel'/(row['Slot ID']+'.xlsx')


def import_one(stage, dest, kind, apply=False):
    src = stage/dest.name
    if dest.exists():
        return {'status':'existing_not_overwritten'}
    if not src.is_file():
        return {'status':'missing_staged_file'}
    metadata = inspect_file(src, kind)
    if not apply:
        return {'status':'ready_to_import', **metadata}
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Copy to exclusive temp file, verify, then publish without overwriting.
    tmp = dest.with_suffix(dest.suffix+'.browser-import.part')
    with tmp.open('xb') as f:
        try:
            with src.open('rb') as original:
                shutil.copyfileobj(original, f)
            f.flush()
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
    try:
        if inspect_file(tmp, kind)['sha256'] != metadata['sha256']:
            raise ValueError('Copy checksum mismatch')
        dest.hardlink_to(tmp)
        return {'status':'imported_readable', **metadata}
    finally:
        tmp.unlink(missing_ok=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', type=Path, default=Path.home()/'Downloads'/'FinLens_HUL')
    p.add_argument('--include-excel', action='store_true')
    p.add_argument('--apply', action='store_true')
    args=p.parse_args()
    stage=args.stage.expanduser().resolve()
    if not stage.is_dir():
        p.error(f'Staging folder does not exist: {stage}')
    rows=load_manifest(ROOT/'data/corpus_manifest_p0_v1.csv')
    entries=[]
    for row,kind,dest in jobs(ROOT,rows,args.include_excel):
        rec={'slot_id':row['Slot ID'],'format':kind,'path':str(dest.relative_to(ROOT)), 'staged_filename':dest.name,'archive_candidate':(ANNUALS if row['FY']=='2025-26' else ARCHIVES) if row['Period']=='FY' else QUARTERS+('2/' if row['FY']=='2023-24' and row['Period']=='Q1' else ''),'actual_download_url':None,'identity_review':'pending','rights_cleared':False}
        try:
            rec.update(import_one(stage,dest,kind,args.apply))
        except Exception as exc:
            rec.update(status='error',error=str(exc))
        entries.append(rec)
        print(rec['status'],dest.name,rec.get('error',''))
    if args.apply:
        out=ROOT/'data/processed/acquisition'
        out.mkdir(parents=True,exist_ok=True)
        path=out/('hul_browser_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
        path.write_text(json.dumps({'entries':entries,'network_calls':0,'identity_verified':0,'rights_cleared':0,'cloud_ingestion_allowed':False},indent=2)+'\n')
        print('Log:',path.relative_to(ROOT))
    else:
        print('Dry run. No imports or network calls.')

if __name__=='__main__':
    main()
