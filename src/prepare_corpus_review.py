"""Prepare a review queue without extracting, uploading or modifying reports."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RIGHTS = ('local_processing','cloud_storage','external_inference','public_display')

def make_queue(rows):
    if len(rows) != 75 or len({r['Slot ID'] for r in rows}) != 75:
        raise ValueError('Expected 75 unique slots')
    result=[]
    for r in rows:
        if r['local_status'] != 'readable_pdf':
            continue
        if not r.get('sha256') or not r.get('local_path'):
            raise ValueError('Readable slot lacks path or checksum: '+r['Slot ID'])
        item={k:r.get(k,'') for k in ('Slot ID','Ticker','FY','Period','Period end','Document type','local_path','sha256','provenance_status','logged_download_url','source_candidate')}
        item.update(source_review='pending', verified_source_url='', source_evidence='', identity_review='pending', observed_company='', observed_period='', observed_document_type='', reporting_basis='pending', revision_status='pending', identity_evidence='', reviewer='', reviewed_on='')
        for k in RIGHTS:
            item[k]='pending'; item[k+'_evidence']=''
        result.append(item)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--root',type=Path,default=ROOT); a=p.parse_args()
    root=a.root.resolve(); src=root/'data/processed/provenance/v1/provenance.csv'
    with src.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    items=make_queue(rows)
    if not items: raise ValueError('No readable reports to review')
    out=root/'data/processed/review/v1'; out.mkdir(parents=True,exist_ok=True)
    path=out/'review_queue.csv'
    if path.exists(): raise FileExistsError(f'{path} already exists; preserve any manual reviews. Use a new version after inventory changes.')
    with path.open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0])); w.writeheader(); w.writerows(items)
    summary={'slots':len(rows),'review_queue':len(items),'missing_or_unreadable':len(rows)-len(items),'by_company':dict(Counter(r['Ticker'] for r in items)),'source_reconciliation_needed':sum(r['provenance_status']!='download_log_hash_match' for r in items),'identity_pending':len(items),'rights_pending':len(items),'cloud_ingestion_allowed':False,'network_calls':0}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2)); print('Output:',path.relative_to(root))
if __name__=='__main__': main()
