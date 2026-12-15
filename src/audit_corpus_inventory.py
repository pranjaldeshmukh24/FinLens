"""Read-only local PDF inventory. No network, API, extraction or database writes."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TICKERS = ('HDFCBANK', 'TCS', 'HINDUNILVR', 'RELIANCE', 'MARUTI')
YEARS = ('2023-24', '2024-25', '2025-26')
PERIODS = ('FY', 'Q1', 'Q2', 'Q3', 'Q4')


def expected_slots():
    return {f'{t}-{y}-{p}-{ "AR" if p == "FY" else "QR"}' for t in TICKERS for y in YEARS for p in PERIODS}


def load_manifest(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    ids = [r['Slot ID'] for r in rows]
    if len(ids) != 75 or set(ids) != expected_slots():
        raise ValueError('Manifest must contain exactly the 75 unique P0 slots')
    for r in rows:
        t, y, p = r['Ticker'], r['FY'], r['Period']
        kind = 'Annual report' if p == 'FY' else 'Quarterly results'
        if r['Slot ID'] != f'{t}-{y}-{p}-{ "AR" if p == "FY" else "QR"}' or r['Document type'] != kind or r['Priority'] != 'P0':
            raise ValueError(f'Inconsistent metadata: {r["Slot ID"]}')
    return rows


def expected_path(root, row):
    kind = 'annual_reports' if row['Period'] == 'FY' else 'quarterly_results'
    return root / 'data' / 'raw' / row['Ticker'] / row['FY'] / kind / (row['Slot ID'] + '.pdf')


def inspect_pdf(path):
    import pdfplumber
    with path.open('rb') as f:
        if not f.read(1024).startswith(b'%PDF-'):
            raise ValueError('Missing PDF signature')
        f.seek(0)
        sha = hashlib.file_digest(f, 'sha256').hexdigest()
    with pdfplumber.open(path) as pdf:
        pages = len(pdf.pages)
        if not pages:
            raise ValueError('No pages')
        _ = pdf.pages[0].width
    return sha, pages, path.stat().st_size


def audit(root, rows):
    results = []
    for r in rows:
        path = expected_path(root, r)
        out = dict(r, local_status='missing', local_path=str(path.relative_to(root)), sha256='', pages='', bytes='', identity_review='Pending', local_use_rights='Pending', cloud_rights='Pending', detail='')
        if path.exists():
            try:
                out['sha256'], out['pages'], out['bytes'] = inspect_pdf(path)
                out['local_status'] = 'readable_pdf'
            except Exception as exc:
                out['local_status'] = 'invalid_or_unreadable'
                out['detail'] = str(exc)
        results.append(out)
    counts = Counter(r['sha256'] for r in results if r['sha256'])
    for r in results:
        r['duplicate_hash'] = 'yes' if r['sha256'] and counts[r['sha256']] > 1 else 'no'
    summary = {'expected_slots': len(results), 'local_status': dict(Counter(r['local_status'] for r in results)),
               'by_company': {t: dict(Counter(r['local_status'] for r in results if r['Ticker'] == t)) for t in TICKERS},
               'by_document_type': {k: dict(Counter(r['local_status'] for r in results if r['Document type'] == k)) for k in ('Annual report', 'Quarterly results')},
               'missing_source_candidates': dict(Counter(r['Source candidate type'] for r in results if r['local_status'] != 'readable_pdf')),
               'duplicate_hash_slots': [r['Slot ID'] for r in results if r['duplicate_hash'] == 'yes'],
               'identity_verified': 0, 'rights_cleared': 0, 'cloud_ingestion_allowed': False, 'network_calls': 0}
    return results, summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    args = p.parse_args()
    root = args.root.resolve()
    rows = load_manifest(root/'data/corpus_manifest_p0_v1.csv')
    results, summary = audit(root, rows)
    out = root/'data/processed/inventory/v1'
    out.mkdir(parents=True, exist_ok=True)
    with (out/'inventory.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(results[0])); w.writeheader(); w.writerows(results)
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))
    print('Output:', out.relative_to(root))


if __name__ == '__main__':
    main()
