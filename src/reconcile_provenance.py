"""Reconcile local acquisition logs with inventory; no PDF content or network access."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]

def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def collect_logs(root):
    entries = defaultdict(list)
    files = sorted((root/'data/processed/acquisition').glob('*.json'))
    sample = root/'data/raw/sample_download_log.csv'
    if sample.exists():
        files.append(sample)
    for path in files:
        if path.suffix == '.csv':
            rows = read_csv(path)
        else:
            data = json.loads(path.read_text(encoding='utf-8'))
            rows = data.get('entries', []) if isinstance(data, dict) else data
        if not isinstance(rows, list):
            raise ValueError(f'Unexpected log structure: {path}')
        for row in rows:
            if isinstance(row, dict) and row.get('slot_id'):
                entries[row['slot_id']].append((str(path.relative_to(root)), row))
    return entries

def reconcile(row, logs):
    out = {k: row.get(k, '') for k in ('Slot ID','Ticker','FY','Period','Period end','Document type','local_path','local_status','sha256','pages','duplicate_hash')}
    out.update(provenance_status='missing', logged_download_url='', source_candidate=row.get('Direct evidence URL',''), log_paths='', identity_review='pending', reporting_basis='pending', local_processing_rights='pending', cloud_storage_rights='pending', external_inference_rights='pending', public_display_rights='pending')
    if row.get('local_status') != 'readable_pdf':
        return out
    if not row.get('sha256'):
        out['provenance_status']='missing_inventory_hash'; return out
    matching = [(p,r) for p,r in logs if r.get('sha256') == row['sha256']]
    urls = set(); paths = set()
    for p,r in matching:
        url = r.get('final_url') or r.get('url') or r.get('source_url') or ''
        # already_present means no download occurred; source candidate isn't provenance.
        if r.get('status') in {'downloaded_readable_pdf','downloaded'} and urlparse(url).scheme == 'https' and urlparse(url).hostname:
            urls.add(url); paths.add(p)
    out['log_paths'] = '; '.join(sorted(paths or {p for p,r in matching}))
    if len(urls)==1:
        out['provenance_status']='download_log_hash_match'; out['logged_download_url']=next(iter(urls))
    elif len(urls)>1:
        out['provenance_status']='multiple_logged_urls_review'; out['logged_download_url']='; '.join(sorted(urls))
    elif matching:
        out['provenance_status']='existing_file_hash_match_source_unverified'
    elif logs:
        out['provenance_status']='no_matching_log_hash'
    else:
        out['provenance_status']='no_acquisition_log'
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--root',type=Path,default=ROOT); a=p.parse_args()
    root=a.root.resolve(); rows=read_csv(root/'data/processed/inventory/v1/inventory.csv')
    if len(rows)!=75 or len({r['Slot ID'] for r in rows})!=75: raise ValueError('Expected 75 unique inventory slots')
    logs=collect_logs(root); results=[reconcile(r,logs.get(r['Slot ID'],[])) for r in rows]
    summary={'slots':len(results),'provenance_status':dict(Counter(r['provenance_status'] for r in results)), 'identity_verified':0,'rights_cleared':0,'cloud_ingestion_allowed':False,'network_calls':0}
    out=root/'data/processed/provenance/v1'; out.mkdir(parents=True,exist_ok=True)
    with (out/'provenance.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0])); w.writeheader(); w.writerows(results)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2)); print('Output:',out.relative_to(root))
if __name__=='__main__': main()
