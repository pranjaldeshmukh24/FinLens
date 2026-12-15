"""FinLens EXP-002: local, document-specific layout pilot. No network or database writes.
Only the reviewed TCS PDF version is supported. All results remain pending review.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
SLOT = 'TCS-2025-26-Q4-QR'
SHA = 'b9c5bc2232b3471b462869b1a9ddd0d5fbd5a36e73e361b5942725f0f39730c6'
BASELINE = ROOT / 'data/processed/extraction/pages_9-13' / SLOT / f'{SLOT}_{SHA[:12]}.json'
OUT = ROOT / 'data/processed/extraction/layout_pilot_v2' / SLOT
# Page-specific coordinates and column labels, calibrated on this exact PDF only.
PERIODS = ['quarter ended 2026-03-31', 'quarter ended 2025-12-31',
           'quarter ended 2025-03-31', 'year ended 2026-03-31', 'year ended 2025-03-31']
CONFIG = {
    9: ('consolidated financial results', 120, 753, 322, [362, 416, 471, 526, 581], PERIODS),
    10: ('consolidated segment information', 90, 305, 278, [315, 373, 431, 490, 548], PERIODS),
    11: ('consolidated balance sheet', 75, 763, 424, [480, 569], ['as at 2026-03-31', 'as at 2025-03-31']),
}
NUMBER = re.compile(r'(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?')

def valid_cell(s):
    if s == '-':
        return True
    if s.startswith('(') and s.endswith(')'):
        s = s[1:-1]
    return bool(NUMBER.fullmatch(s))

def extract_page(page):
    lines = page.extract_text_lines(return_chars=False)
    raw_text = page.extract_text() or ''
    result = {'pdf_page': page.page_number, 'raw_page_text': raw_text,
              'quality_status': 'pending_review'}
    if page.page_number not in CONFIG:
        result.update(kind='narrative_notes', rows=[], warnings=['review note text and currency symbols; no table generated'])
        return result
    name, ymin, ymax, boundary, anchors, periods = CONFIG[page.page_number]
    words = page.extract_words()
    rows = []
    for line in lines:
        if not ymin <= line['top'] <= ymax:
            continue
        # Assign words by vertical overlap/center and numeric right-edge positions.
        selected = sorted((w for w in words if line['top']-0.8 <= (w['top']+w['bottom'])/2 <= line['bottom']+0.8), key=lambda w:w['x0'])
        labels, cells, extra = [], [[] for _ in anchors], []
        for w in selected:
            if w['x0'] < boundary:
                labels.append(w['text'])
                continue
            nearest = min(range(len(anchors)), key=lambda i:abs(w['x1']-anchors[i]))
            if abs(w['x1']-anchors[nearest]) <= 10:
                cells[nearest].append(w['text'])
            else:
                extra.append(w['text'])
        label = ' '.join(labels)
        values = [' '.join(v) or None for v in cells]
        issues = []
        if any(v is not None for v in values):
            if not label: issues.append('missing_metric_label')
            if any(v is None for v in values): issues.append('missing_period_cell')
            if any(v is not None and not valid_cell(v) for v in values): issues.append('invalid_numeric_format')
            # EPS and dividends have different units, and wrapped labels need review.
            if page.page_number == 9 and line['top'] >= 665: issues.append('review_row_specific_unit_or_label')
        else:
            issues.append('heading_or_wrapped_label_review')
        if extra: issues.append('unassigned_words')
        rows.append({'label_raw': label, 'values_raw': values, 'raw_line': line['text'],
                     'unassigned_words': extra, 'source_locator': {'pdf_page':page.page_number,
                       'bbox_pt_top_origin':[round(line[k],3) for k in ('x0','top','x1','bottom')]},
                     'flags': issues, 'quality_status': 'pending_review'})
    result.update(kind='financial_table_candidate', section=name, reporting_basis='consolidated',
                  column_periods=periods, metadata_origin='manually configured for this exact PDF; verify',
                  currency='INR', default_unit='crore (review exceptions at row level)',
                  raw_header_lines=[l['text'] for l in lines if l['top']<ymin],
                  raw_after_table_lines=[l['text'] for l in lines if l['top']>ymax], rows=rows,
                  warnings=['No automated approval; review all labels, signs, numbers, units, context and note associations.'])
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline', type=Path, default=BASELINE)
    ap.add_argument('--pdf', type=Path, help='Optional local path to the exact reviewed PDF')
    ap.add_argument('--out', type=Path, default=OUT)
    args=ap.parse_args()
    data=json.loads(args.baseline.read_text(encoding='utf-8'))
    doc=data['document']
    if doc['sha256']!=SHA or doc['slot_id']!=SLOT or [p['pdf_page'] for p in data['pages']]!=list(range(9,14)):
        ap.error('Expected exact TCS V1 pages 9-13 baseline')
    path=args.pdf or ROOT/doc['local_path']
    if hashlib.sha256(path.read_bytes()).hexdigest()!=SHA:
        ap.error('PDF fingerprint mismatch; do not apply this template')
    with pdfplumber.open(path) as pdf:
        results=[extract_page(pdf.pages[n-1]) for n in range(9,14)]
    args.out.mkdir(parents=True,exist_ok=True)
    dest=args.out/f'{SLOT}_{SHA[:12]}_layout_v2.json'
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps({'document':{**doc,'extractor_version':'tcs-layout-pilot-v2','pdfplumber_version':pdfplumber.__version__,'quality_status':'pending_review','rights_status':'pending_review','scope':'one PDF template; not general-purpose'},'pages':results},indent=2,ensure_ascii=False),encoding='utf-8')
    tmp.replace(dest)
    for p in results:
        rows=[r for r in p['rows'] if any(v is not None for v in r['values_raw'])]
        flagged=sum(bool(r['flags']) for r in rows)
        print(f"Page {p['pdf_page']}: {p['kind']} | {len(rows)} numeric candidate rows | {flagged} flagged numeric rows")
    print('Output:',dest)
    print('All data pending review. V1 preserved. No database writes.')

if __name__=='__main__':
    main()
