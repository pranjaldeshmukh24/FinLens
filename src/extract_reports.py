"""FinLens local PDF extraction baseline. No API calls or database writes.
Reads Step 21 download log; retains page text, candidate tables, and provenance.
All extracted data is pending human review; no automatic approval.
"""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
LOG = RAW / 'sample_download_log.csv'
OUT = ROOT / 'data' / 'processed' / 'extraction'
VERSION = 'pdfplumber-baseline-v1'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def stable_id(*parts):
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def candidate_lines(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    # Heuristics only. Complete original page text remains available.
    notes = [line for line in lines if re.match(
        r'^(?:notes?\b|\*+\s*|#\s+|\(?[a-z]\)\s+)', line, re.I)]
    context = [line for line in lines if re.search(
        r'\b(?:consolidated|standalone|crores?|lakhs?|millions?|billions?|inr|usd|quarter ended|year ended)\b|₹', line, re.I)]
    headings = [line for line in lines if len(line) <= 100 and (
        (line.isupper() and any(c.isalpha() for c in line)) or re.search(
            r'financial (?:results|statements)|statement of (?:profit|cash flows)|balance sheet', line, re.I))]
    return headings, notes, context


def extract_page(page, doc_id):
    number = page.page_number
    text = page.extract_text() or ''
    headings, notes, context = candidate_lines(text)
    tables = []
    # First try ruled tables. A text-alignment fallback is a candidate, not proof.
    detected = page.find_tables()
    method = 'lines'
    if not detected and len(re.findall(r'\d[\d,.]*', text)) >= 8:
        detected = page.find_tables({'vertical_strategy': 'text', 'horizontal_strategy': 'text', 'min_words_vertical': 3, 'min_words_horizontal': 1})
        method = 'text_alignment'
    for i, table in enumerate(detected, 1):
        cells = table.extract()
        if len(cells) < 2 or max((len(row) for row in cells), default=0) < 2:
            continue
        # All rows and cells kept exactly as returned, including nulls and blanks.
        box = [round(float(v), 3) for v in table.bbox]
        tables.append({'block_id': stable_id(doc_id, VERSION, number, 'table', i, box),
                       'kind': 'table', 'page_from': number, 'page_to': number,
                       'source_locator': {'pdf_page': number, 'bbox_pt_top_origin': box},
                       'table_index': i, 'method': method, 'table_json': cells,
                       'quality_status': 'pending_review'})
    flags = []
    if len(text.strip()) < 40:
        flags.append('little_or_no_text_check_scan_or_image')
    if '\ufffd' in text or '(cid:' in text:
        flags.append('possible_encoding_problem')
    if method == 'text_alignment' and tables:
        flags.append('text_alignment_tables_may_be_false_positives')
    return {'pdf_page': number, 'printed_page': None, 'width_pt': float(page.width),
            'height_pt': float(page.height), 'status': 'extracted_pending_review',
            'quality_flags': flags,
            'text_block': {'block_id': stable_id(doc_id, VERSION, number, 'page_text'),
                           'kind': 'text', 'page_from': number, 'page_to': number,
                           'source_locator': {'pdf_page': number}, 'full_text': text,
                           'heading_candidates': headings, 'footnote_candidates': notes,
                           'financial_context_candidates': context,
                           'quality_status': 'pending_review'},
            'table_blocks': tables}


def parse_range(value):
    match = re.fullmatch(r'(\d+)(?:-(\d+))?', value)
    if not match:
        raise argparse.ArgumentTypeError('Use a PDF page range such as 12-15 or 12')
    start, end = int(match[1]), int(match[2] or match[1])
    if start < 1 or end < start:
        raise argparse.ArgumentTypeError('Page numbers must be positive and ordered')
    return start, end


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--slot', help='Extract one Slot ID from the download log')
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--pages', type=parse_range, help='PDF viewer page range; requires --slot')
    scope.add_argument('--all-pages', action='store_true', help='Extract every page of selected files')
    args = parser.parse_args()
    if args.pages and not args.slot:
        parser.error('--pages requires --slot')
    if not LOG.exists():
        parser.exit(1, 'No Step 21 download log. Complete the permitted downloads first.\n')
    with LOG.open(encoding='utf-8-sig', newline='') as f:
        records = list(csv.DictReader(f))
    if args.slot:
        if not re.fullmatch(r'[A-Za-z0-9_-]+', args.slot):
            parser.error('Invalid Slot ID')
        records = [r for r in records if r['slot_id'] == args.slot]
        if not records:
            parser.exit(1, 'Slot ID not found in download log.\n')
    tag = 'all_pages' if args.all_pages else ('pages_%d-%d' % args.pages if args.pages else 'first_5_pages')
    out = OUT / tag / (args.slot or 'sample')
    out.mkdir(parents=True, exist_ok=True)
    results = []
    fields = ['slot_id', 'status', 'source_pages', 'attempted_pages', 'extracted_pages', 'flagged_pages', 'candidate_tables', 'failed_pages', 'output_path', 'detail']
    for record in records:
        slot = record['slot_id']
        result = dict.fromkeys(fields, '')
        result['slot_id'] = slot
        try:
            if record['status'] not in {'downloaded', 'already_present'}:
                result.update(status='skipped', detail='No successful Step 21 download')
                continue
            if not re.fullmatch(r'[A-Za-z0-9_-]+', slot):
                raise ValueError('Unsafe slot ID')
            path = (ROOT / record['local_path']).resolve()
            if not path.is_relative_to(RAW.resolve()) or path.suffix.lower() != '.pdf':
                raise ValueError('Input must be a PDF inside data/raw')
            sha = digest(path)
            if sha != record['sha256']:
                raise ValueError('SHA-256 mismatch; verify original file before extraction')
            doc_id = stable_id(record['source_url'], sha)
            with pdfplumber.open(path) as pdf:
                total = len(pdf.pages)
                start, end = args.pages or (1, total if args.all_pages else min(5, total))
                if start > total or end > total:
                    raise ValueError(f'Page range outside PDF: {total} pages')
                dest = out / f'{slot}_{sha[:12]}.json'
                # Stream pages into an atomic JSON file; a full annual report can be large.
                tmp = dest.with_suffix('.json.tmp')
                metadata = {'extractor_version': VERSION, 'pdfplumber_version': pdfplumber.__version__,
                            'doc_id': doc_id, 'slot_id': slot, 'ticker': record['ticker'],
                            'report_fy': record['fy'], 'report_period': record['period'],
                            'source_url': record['source_url'], 'final_url': record['final_url'],
                            'local_path': record['local_path'], 'sha256': sha, 'source_pages': total,
                            'selected_pages': [start, end], 'rights_status': 'pending_review',
                            'quality_status': 'pending_review',
                            'warning': 'Page text may duplicate tables. Do not index both without deduplication. PDF page numbers may differ from printed pages.'}
                extracted = flagged = tables = failed = 0
                with tmp.open('w', encoding='utf-8') as f:
                    f.write('{\n"document": ' + json.dumps(metadata, ensure_ascii=False) + ',\n"pages": [\n')
                    for n in range(start, end + 1):
                        page = pdf.pages[n-1]
                        try:
                            item = extract_page(page, doc_id)
                            extracted += 1
                            flagged += bool(item['quality_flags'])
                            tables += len(item['table_blocks'])
                        except Exception as exc:
                            failed += 1
                            item = {'pdf_page': n, 'status': 'failed', 'quality_status': 'quarantined', 'detail': str(exc)}
                        finally:
                            page.close()
                        if n != start:
                            f.write(',\n')
                        json.dump(item, f, ensure_ascii=False)
                        if n == end or (n-start+1) % 25 == 0:
                            print(f'  {slot}: {n-start+1}/{end-start+1} pages attempted', flush=True)
                    f.write('\n]}\n')
                tmp.replace(dest)
                result.update(status='partial_failure' if failed else 'extracted_pending_review',
                              source_pages=total, attempted_pages=end-start+1,
                              extracted_pages=extracted, flagged_pages=flagged,
                              candidate_tables=tables, failed_pages=failed,
                              output_path=str(dest.relative_to(ROOT)))
        except Exception as exc:
            result.update(status='failed', detail=str(exc))
        finally:
            results.append(result)
            print(f"{slot}: {result['status']} | pages={result['extracted_pages']} | tables={result['candidate_tables']} | flagged={result['flagged_pages']} {result['detail']}", flush=True)
    log_path = out / 'extraction_log.csv'
    with log_path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)
    print(f"\nSummary: {sum(r['status']=='extracted_pending_review' for r in results)} fully processed, {sum(r['status']=='partial_failure' for r in results)} partial, {sum(r['status']=='failed' for r in results)} failed, {sum(r['status']=='skipped' for r in results)} skipped.")
    print('Candidate tables:', sum(int(r['candidate_tables'] or 0) for r in results))
    print('Log:', log_path.relative_to(ROOT))
    print('All outputs require manual source, rights and extraction review. No database writes.')
    if not any(r['extracted_pages'] for r in results):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
