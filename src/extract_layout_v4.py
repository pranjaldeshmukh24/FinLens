"""FinLens EXP-004: cross-company layout pilot, local-only, pending manual review."""
import argparse, hashlib, json, re
from pathlib import Path
import pdfplumber
ROOT=Path(__file__).resolve().parents[1]
# Page layouts calibrated to the exact two reviewed PDF versions, not inferred.
TCS_PERIODS=['quarter ended 2026-03-31','quarter ended 2025-12-31','quarter ended 2025-03-31','year ended 2026-03-31','year ended 2025-03-31']
HUL_PERIODS=['quarter ended 2025-06-30','quarter ended 2024-06-30','quarter ended 2025-03-31','year ended 2025-03-31']
# section, top, bottom, column boundaries (left to right), label column, periods
CONFIG={
'TCS-2025-26-Q4-QR': {'sha':'b9c5bc2232b3471b462869b1a9ddd0d5fbd5a36e73e361b5942725f0f39730c6','pages':{
9:('consolidated financial results',120,760,[0,322,377,431,486,541,612],0,TCS_PERIODS),
10:('consolidated segment information',90,305,[0,278,328,386,444,503,612],0,TCS_PERIODS),
11:('consolidated balance sheet',75,763,[0,424,495,612],0,['as at 2026-03-31','as at 2025-03-31']),12:None,13:None}},
'HINDUNILVR-2025-26-Q1-QR': {'sha':'337f78973fbf9618b7e4a9b423cd1885c7d19f86bcf97154b556cc1d0974148c','pages':{
5:('consolidated financial results',185,714,[0,106,167,452,517,612],2,HUL_PERIODS),
6:('consolidated segment information',180,497,[0,169,212,438,484,612],2,HUL_PERIODS),7:None}}
}
CONFIG.update({'HDFCBANK-2024-25-Q4-QR': {'sha': '6c5f091ab14a7d3b97114fe2d59a6a148722e9e67cf43d34cabe10181954cbd7', 'pages': {9: ('consolidated financial results', 195, 576, [0, 290, 345, 402, 459, 516, 596], 0, ['quarter ended 2025-03-31', 'quarter ended 2024-12-31', 'quarter ended 2024-03-31', 'year ended 2025-03-31', 'year ended 2024-03-31'])}}, 'RELIANCE-2025-26-Q1-QR': {'sha': 'b79e0a7b7d7ef916d82dfcefd5cc062acae9622d1ab3a588ae4b9942e379de71', 'pages': {11: ('consolidated financial results', 189, 634, [0, 287, 350, 423, 496, 598], 0, ['quarter ended 2025-06-30', 'quarter ended 2025-03-31', 'quarter ended 2024-06-30', 'year ended 2025-03-31'])}}, 'MARUTI-2024-25-Q4-QR': {'sha': 'd0c8789bb8fc65d7b1e0f35cce0c9e7444f94f202ed23523fdb61fcb317b19fa', 'pages': {5: None}}})
NUMBER=re.compile(r'(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?')
def valid(s):
    if s=='-': return True
    if s.startswith('(') and s.endswith(')'): s=s[1:-1]
    return bool(NUMBER.fullmatch(s))
def cell(words):
    raw=' '.join(w['text'] for w in words) or None
    if raw is None: return raw,None,[]
    if valid(raw): return raw,raw,[]
    joined=''.join(w['text'] for w in words)
    # Only join touching/nearly touching numeric fragments within one column.
    gaps=[b['x0']-a['x1'] for a,b in zip(words,words[1:])]
    if len(words)>1 and all(-2<=g<=2 for g in gaps) and valid(joined):
        return raw,joined,['numeric_fragments_joined_review']
    return raw,None,['invalid_numeric_format']
def extract(page, cfg):
    raw=page.extract_text() or ''
    result={'pdf_page':page.page_number,'raw_page_text':raw,'quality_status':'pending_review'}
    if cfg is None: return dict(result,kind='narrative_notes',rows=[],warnings=['Review notes and numeric context; not approved.'])
    section,y0,y1,edges,label_idx,periods=cfg
    words=page.extract_words(x_tolerance=1,y_tolerance=2)
    lines=page.extract_text_lines(return_chars=False)
    rows=[]; previous_heading=None
    for line in lines:
        if not y0<=line['top']<=y1: continue
        selected=sorted((w for w in words if line['top']-.8<=(w['top']+w['bottom'])/2<=line['bottom']+.8),key=lambda w:w['x0'])
        buckets=[[] for _ in edges[1:]]; flags=[]
        for w in selected:
            center=(w['x0']+w['x1'])/2
            ix=next((i for i in range(len(buckets)) if edges[i]<=center<edges[i+1]),None)
            if ix is None: flags.append('unassigned_word'); continue
            if w['x0']<edges[ix]-1 or w['x1']>edges[ix+1]+1: flags.append('word_crosses_column_boundary')
            buckets[ix].append(w)
        label=' '.join(w['text'] for w in buckets[label_idx]); vals=[]; candidates=[]
        for i,bucket in enumerate(buckets):
            if i==label_idx: continue
            a,b,f=cell(bucket);vals.append(a);candidates.append(b);flags.extend(f)
        if not any(v is not None for v in vals):
            previous_heading=label or previous_heading;flags.append('heading_or_wrapped_label_review')
        else:
            if not label: flags.append('missing_metric_label')
            if any(v is None for v in vals): flags.append('missing_period_cell')
            if re.search(r'per\s*share|per\s*equity\s*share|\(in Rs\.\)|percentage|per\s*equityshare|dividend|\bEPS\b|\bratio\b|face value',label,re.I): flags.append('review_row_specific_unit')
        rows.append({'label_raw':label,'values_raw':vals,'values_candidate':candidates,'preceding_text_only_line':previous_heading,'raw_line':line['text'],'source_locator':{'pdf_page':page.page_number,'bbox_pt_top_origin':[round(line[k],3) for k in ('x0','top','x1','bottom')]},'flags':sorted(set(flags)),'quality_status':'pending_review'})
    # A text-only line after a numeric row may be a wrapped label, not a heading.
    for i, row in enumerate(rows[:-1]):
        following=rows[i+1]
        if any(v is not None for v in row['values_raw']) and row['values_raw']==following['values_raw']:
            for candidate in (row,following):
                candidate['flags']=sorted(set(candidate['flags']+['adjacent_duplicate_values_review']))
        if any(v is not None for v in row['values_raw']) and not any(v is not None for v in following['values_raw']):
            row['flags']=sorted(set(row['flags']+['following_text_line_review']))
    return dict(result,kind='financial_table_candidate',section=section,reporting_basis='consolidated',currency='INR',default_unit='crore; review row exceptions',column_periods=periods,metadata_origin='manually configured for exact PDF version; verify',rows=rows,raw_header_lines=[l['text'] for l in lines if l['top']<y0],raw_after_table_lines=[l['text'] for l in lines if l['top']>y1],warnings=['All rows pending review. Preceding text-only line is not a validated hierarchy; wrapped labels and notes require review. Segment assets/liabilities are point-in-time; review row-level period semantics.'])
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--slot',required=True,choices=CONFIG);ap.add_argument('--pdf',type=Path);ap.add_argument('--out',type=Path,default=ROOT/'data/processed/extraction/layout_v4');args=ap.parse_args()
    cfg=CONFIG[args.slot]; matches=list((ROOT/'data/raw').rglob(args.slot+'.pdf')) if args.pdf is None else [args.pdf]
    if len(matches)!=1: ap.error('Expected exactly one local PDF. Use --pdf to specify it.')
    path=matches[0]; sha=hashlib.sha256(path.read_bytes()).hexdigest()
    if sha!=cfg['sha']: ap.error('PDF fingerprint mismatch; layout not approved for this file version.')
    with pdfplumber.open(path) as pdf: pages=[extract(pdf.pages[n-1],c) for n,c in cfg['pages'].items()]
    if args.slot=='MARUTI-2024-25-Q4-QR':
        for p in pages:
            p.update(kind='quarantined_text_layer',quality_status='quarantined',warnings=['Severe character and punctuation corruption. Do not index or parse numeric values. Obtain a cleaner official source or verify against page image.'])
    dest=args.out/args.slot/f'{args.slot}_{sha[:12]}_layout_v4.json';dest.parent.mkdir(parents=True,exist_ok=True)
    payload={'document':{'slot_id':args.slot,'sha256':sha,'local_path':str(path),'extractor_version':'configurable-layout-v4','pdfplumber_version':pdfplumber.__version__,'quality_status':'quarantined' if args.slot=='MARUTI-2024-25-Q4-QR' else 'pending_review','rights_status':'pending_review'},'pages':pages}
    tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding='utf-8');tmp.replace(dest)
    for p in pages:
        rows=[r for r in p['rows'] if any(v is not None for v in r['values_raw'])];print(f"Page {p['pdf_page']}: {p['kind']} | {len(rows)} numeric candidate rows | {sum(bool(r['flags']) for r in rows)} flagged")
    print('Output:',dest);print('No automatic approval or database writes.')
if __name__=='__main__': main()
