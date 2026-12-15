"""Load reviewed annual rows, recheck local source identity and text, and retain versions.
This is a source-specific mapping pilot, not a general annual-report extractor.
No network calls, approval, or database writes.
"""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import pypdfium2 as pdfium

TICKERS = ('HDFCBANK','TCS','HINDUNILVR','RELIANCE','MARUTI')
YEARS = ('2023-24','2024-25','2025-26')
ROOT = Path(__file__).resolve().parents[1]
REGISTER = Path('datasets/private/annual_core_readings_v1.json')
OUTPUT = Path('data/processed/extraction/annual_core_v1')
REGISTER_HASH = '6dfd990135356c48f266041469600d95e48c7494b1e5dd8184a74157482fbd76'


def sha256(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def norm(text):
    return re.sub(r'\s+', '', text).casefold()


def amount(value, unit):
    if not isinstance(value, str) or not re.fullmatch(r'-?\d+(?:\.\d+)?', value):
        raise ValueError(f'Invalid frozen amount: {value!r}')
    if unit not in ('INR crore','INR million'):
        raise ValueError(f'Unknown unit: {unit}')
    return Decimal(value) / (10 if unit == 'INR million' else 1)


def format_amount(n):
    return format(n, 'f')


def expected_path(slot):
    m = re.fullmatch(r'(HDFCBANK|TCS|HINDUNILVR|RELIANCE|MARUTI)-(2023-24|2024-25|2025-26)-FY-AR', slot)
    if not m:
        raise ValueError(f'Invalid slot: {slot}')
    ticker, year = m.groups()
    return Path('data/raw') / ticker / year / 'annual_reports' / (slot + '.pdf')


def row_anchor_present(row, text):
    # Match the entire frozen row, including both numeric columns. No glyph substitutions.
    return norm(row['source_text_line']) in {norm(line) for line in text.splitlines()}


def read_page(doc, page):
    if not 1 <= page <= len(doc):
        raise ValueError(f'Invalid source page {page}')
    pg = doc[page-1]
    try:
        tp = pg.get_textpage()
        try:
            return tp.get_text_range()
        finally:
            tp.close()
    finally:
        pg.close()


def validate_register(rows):
    if len(rows) != 105:
        raise ValueError('Expected 105 reviewed rows')
    groups = defaultdict(list)
    for r in rows:
        path = expected_path(r['slot_id'])
        if Path(r['source_path']) != path:
            raise ValueError('Unexpected source path')
        ticker, year = path.parts[2:4]
        if (r['ticker'],r['financial_year']) != (ticker,year) or r['basis'] != 'consolidated':
            raise ValueError('Ticker/year/basis mismatch')
        year_end = int(year[:4])+1
        if r['period_end'] != f'{year_end}-03-31' or r['prior_period_end'] != f'{year_end-1}-03-31':
            raise ValueError('Invalid period metadata')
        if r['metric']=='total_assets':
            if (r['period_kind'],r['duration_months'],r['statement_type'])!=('point_in_time',0,'balance_sheet'):
                raise ValueError('Assets must be point in time')
        elif (r['period_kind'],r['duration_months'])!=('duration',12):
            raise ValueError('Annual flows must have 12-month duration')
        if (r['current_column_number'],r['prior_column_number'])!=(1,2):
            raise ValueError('Unexpected value column')
        if r['unit']!=('INR million' if ticker=='MARUTI' else 'INR crore'):
            raise ValueError('Unexpected source unit')
        for k in ('current_source_value','prior_source_value'):
            amount(r[k],r['unit'])
        groups[r['slot_id']].append(r)
    if set(groups)!={f'{c}-{y}-FY-AR' for c in TICKERS for y in YEARS}:
        raise ValueError('Annual report coverage mismatch')
    for slot,g in groups.items():
        ticker=g[0]['ticker']; expected={'total_assets','total_income','net_operating_cash_flow','net_investing_cash_flow','net_financing_cash_flow'}
        expected.update(('interest_earned','net_profit_attributable_to_group') if ticker=='HDFCBANK' else ('revenue_from_operations','profit_for_period'))
        if len(g)!=7 or {r['metric'] for r in g}!=expected:
            raise ValueError(f'{slot}: duplicate or missing metric')
        if len({(r['source_sha256'],r['source_pages']) for r in g})!=1:
            raise ValueError(f'{slot}: inconsistent source metadata')
    return groups


def verify_report(root, rows):
    path=root/expected_path(rows[0]['slot_id'])
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('Source outside project')
    expected=rows[0]['source_sha256']
    if sha256(path)!=expected:
        raise ValueError(f'{path}: source checksum mismatch; do not bypass')
    doc=pdfium.PdfDocument(path)
    try:
        if len(doc)!=rows[0]['source_pages']:
            raise ValueError('Source page count mismatch')
        texts={p:read_page(doc,p) for p in {r['pdf_page'] for r in rows}}
        for r in rows:
            if not row_anchor_present(r,texts[r['pdf_page']]):
                raise ValueError(f"{r['slot_id']} p{r['pdf_page']} {r['metric']}: frozen source row not found; inspect text extraction difference")
    finally:
        doc.close()
    if sha256(path)!=expected:
        raise ValueError('Source changed during review')


def observation(row, prior=False):
    which='prior' if prior else 'current'
    val=row[f'{which}_source_value']
    period=row['prior_period_end'] if prior else row['period_end']
    result={k:v for k,v in row.items() if k not in ('current_source_value','prior_source_value','current_column_number','prior_column_number','prior_period_end','period_end')}
    year_end=int(period[:4])
    result.update(source_financial_year=row['financial_year'],financial_year=f'{year_end-1}-{year_end%100:02d}',period_end=period,source_column_number=row[f'{which}_column_number'],original_value=val,original_unit=row['unit'],normalized_value=format_amount(amount(val,row['unit'])),normalized_unit='INR crore',reporting_version='subsequent_annual_comparative' if prior else 'original_annual_current_column',in_scope=period>='2024-03-31',approved_for_ingestion=False,calculation_allowed=False,independent_human_review=False)
    result['observation_id']=hashlib.sha256(json.dumps([row['slot_id'],row['metric'],period,row['source_sha256'],result['source_column_number']],separators=(',',':')).encode()).hexdigest()
    return result


def compare_versions(current, comparative):
    idx={(r['ticker'],r['metric'],r['period_end']):r for r in current}
    out=[]
    for b in comparative:
        if not b['in_scope']:
            continue
        a=idx.get((b['ticker'],b['metric'],b['period_end']))
        if a is None:
            raise ValueError('Missing originally reported annual value')
        delta=Decimal(b['normalized_value'])-Decimal(a['normalized_value'])
        out.append(dict(ticker=b['ticker'],metric=b['metric'],period_end=b['period_end'],original_observation_id=a['observation_id'],comparative_observation_id=b['observation_id'],original_slot=a['slot_id'],comparative_slot=b['slot_id'],original_pdf_page=a['pdf_page'],comparative_pdf_page=b['pdf_page'],original_crore=a['normalized_value'],comparative_crore=b['normalized_value'],delta_crore=format_amount(delta),numeric_status='different' if delta else 'exact_agreement',original_scope=a['operations_scope'],comparative_scope=b['operations_scope'],decision='review_required',calculation_allowed=False,approved_for_ingestion=False))
    return out


def build(root):
    reg=root/REGISTER
    if sha256(reg)!=REGISTER_HASH:
        raise ValueError('Frozen annual register changed')
    rows=json.loads(reg.read_text())['rows']
    groups=validate_register(rows)
    for slot,g in groups.items():
        verify_report(root,g)
        print(slot, '7 reviewed rows matched source anchors')
    current=[observation(r) for r in rows]
    comparative=[observation(r,True) for r in rows]
    versions=compare_versions(current,comparative)
    if len(versions)!=70:
        raise ValueError('Expected 70 in-scope annual version comparisons')
    summary=dict(version='annual-core-v1',reports=len(groups),source_files_hash_checked=len(groups),source_rows_matched=len(rows),current_year_candidates=len(current),comparative_candidates=len(comparative),in_scope_comparative_candidates=sum(r['in_scope'] for r in comparative),by_method=dict(Counter(r['method'] for r in rows)),by_company=dict(Counter(r['ticker'] for r in rows)),annual_version_comparisons=len(versions),version_status=dict(Counter(r['numeric_status'] for r in versions)),verified_facts=0,execution_allowed=0,cloud_ingestion_allowed=False,network_calls=0)
    # Write only after successful full verification. All outputs are separate from existing registers.
    output=root/OUTPUT; output.mkdir(parents=True,exist_ok=True)
    for name,obj in [('current_candidates',current),('comparative_candidates',comparative),('version_review',versions),('summary',summary)]:
        (output/(name+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--local-use-confirmed',action='store_true'); a=p.parse_args()
    if not a.local_use_confirmed:
        p.error('Confirm local project use with --local-use-confirmed')
    print(json.dumps(build(ROOT),indent=2)); print('Output:',OUTPUT)


if __name__=='__main__':
    main()
