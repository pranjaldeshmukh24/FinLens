"""Export a private, source-bound annual statement review packet; no facts approved."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
import zipfile

import pypdfium2 as pdfium

CATEGORIES = ('income_statement', 'balance_sheet', 'cash_flow', 'changes_in_equity')
TICKERS = ('HDFCBANK', 'TCS', 'HINDUNILVR', 'RELIANCE', 'MARUTI')
YEARS = ('2023-24', '2024-25', '2025-26')


def sha256(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def select_pages(record):
    n = record['pages']
    selected = {}
    def add(page, reason):
        if 1 <= page <= n:
            selected.setdefault(page, set()).add(reason)
    for category in CATEGORIES:
        candidates = record['review_candidates'][category]
        if any(not isinstance(c['pdf_page'], int) or not 1 <= c['pdf_page'] <= n for c in candidates):
            raise ValueError(f'Invalid candidate page in {category}')
        preferred = [c for c in candidates if c['basis_hint'] == 'consolidated_candidate'] or candidates
        for i, c in enumerate(preferred[:2]):
            page = c['pdf_page']
            add(page, category + '_candidate')
            if i == 0:
                for delta in (-1, 1):
                    add(page + delta, category + '_neighbor')
                if category == 'income_statement':
                    for delta in (-2, 2):
                        add(page + delta, 'income_statement_context')
    if not selected:
        raise ValueError('No candidate pages')
    return {p: sorted(reasons) for p, reasons in sorted(selected.items())}


def expected_source(slot):
    match = re.fullmatch(r'(HDFCBANK|TCS|HINDUNILVR|RELIANCE|MARUTI)-(2023-24|2024-25|2025-26)-FY-AR', slot)
    if not match:
        raise ValueError(f'Unexpected slot: {slot}')
    ticker, year = match.groups()
    return Path('data/raw') / ticker / year / 'annual_reports' / (slot + '.pdf')


def render_signature(page):
    bitmap = page.render(scale=1)
    try:
        im = bitmap.to_pil().convert('RGB')
        return im.size, hashlib.sha256(im.tobytes()).hexdigest()
    finally:
        bitmap.close()


def export_report(record, root, target):
    slot = record['slot_id']
    relative = expected_source(slot)
    if Path(record['source_path']) != relative:
        raise ValueError(f'{slot}: unexpected source path')
    source = root / relative
    if not source.resolve().is_relative_to(root.resolve()):
        raise ValueError(f'{slot}: source outside project')
    if sha256(source) != record['source_sha256']:
        raise ValueError(f'{slot}: source checksum mismatch; refresh discovery')
    pages = select_pages(record)
    original = pdfium.PdfDocument(source)
    subset = pdfium.PdfDocument.new()
    try:
        if len(original) != record['pages']:
            raise ValueError(f'{slot}: source page count mismatch')
        subset.import_pages(original, pages=[p - 1 for p in pages])
        subset.save(target)
        checked = pdfium.PdfDocument(target)
        try:
            if len(checked) != len(pages):
                raise ValueError(f'{slot}: subset page count mismatch')
            for i, p in enumerate(pages):
                a, b = original[p-1], checked[i]
                try:
                    if render_signature(a) != render_signature(b):
                        raise ValueError(f'{slot}: render mismatch at original page {p}')
                finally:
                    a.close(); b.close()
        finally:
            checked.close()
    finally:
        subset.close(); original.close()
    if sha256(source) != record['source_sha256']:
        raise ValueError(f'{slot}: source changed during export')
    return {'slot_id': slot, 'source_path': relative.as_posix(),
            'source_sha256': record['source_sha256'], 'source_pages': record['pages'],
            'packet_file': target.name, 'packet_sha256': sha256(target),
            'page_map': [{'packet_page': i+1, 'original_pdf_page': p, 'selection_reasons': r}
                         for i, (p, r) in enumerate(pages.items())],
            'missing_candidate_categories': record['missing_candidate_categories'],
            'render_checks_passed': len(pages), 'approved_for_ingestion': False}


def build_packet(root):
    queue = root / 'data/processed/extraction/annual_discovery_v1/review_queue.json'
    records = json.loads(queue.read_text())
    expected = {f'{t}-{y}-FY-AR' for t in TICKERS for y in YEARS}
    if len(records) != len(expected) or {r['slot_id'] for r in records} != expected:
        raise ValueError('Discovery queue does not contain exactly 15 expected annual reports')
    out = root / 'data/processed/extraction/annual_statement_packet_v1'
    out.mkdir(parents=True, exist_ok=True)
    name = 'FinLens_Annual_Statement_Review.zip'
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        tmp = Path(tmp)
        entries = []
        for record in records:
            entry = export_report(record, root, tmp / (record['slot_id'] + '_review.pdf'))
            entries.append(entry)
            print(entry['slot_id'], len(entry['page_map']), 'pages, render checks passed', flush=True)
        manifest = {'version': 'annual-statement-packet-v1', 'queue_sha256': sha256(queue),
                    'reports': entries, 'source_documents': len(entries),
                    'source_pages': sum(r['source_pages'] for r in entries),
                    'packet_pages': sum(len(r['page_map']) for r in entries),
                    'verified_facts': 0, 'cloud_ingestion_allowed': False, 'network_calls': 0}
        (tmp / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
        with zipfile.ZipFile(tmp / name, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            for path in sorted(tmp.iterdir()):
                if path.suffix in ('.pdf', '.json'):
                    z.write(path, path.name)
        (tmp / name).replace(out / name)
    print(json.dumps({k:v for k,v in manifest.items() if k != 'reports'}, indent=2))
    print('Output:', out / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-use-confirmed', action='store_true')
    args = parser.parse_args()
    if not args.local_use_confirmed:
        parser.error('Confirm local review with --local-use-confirmed; no cloud ingestion authorized.')
    build_packet(Path.cwd())


if __name__ == '__main__':
    main()
