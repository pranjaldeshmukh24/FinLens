"""Rebuild the consolidated fact index from the owner's prior source readings.

python prepare_numbers.py /path/to/inputs
Input files are kept external. An explicit locator, version and review status
travel with each number. This never changes the approvals of the original app.
"""
from __future__ import annotations

import argparse
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


def build(folder):
    annual_path = folder / 'annual_core_readings_v1.json'
    if annual_path.exists():
        raw = annual_path.read_bytes()
    else:
        with ZipFile(folder / 'FinLens_step29e3_annual_core_mapping.zip') as z:
            raw = z.read('datasets/private/annual_core_readings_v1.json')
    annual = json.loads(raw)['rows']
    review = json.loads((folder / 'annual_quarterly_review.json').read_bytes())
    queue = json.loads((folder / 'review_queue(3).json').read_bytes())
    audit = {(r['slot_id'], r['metric']): r for r in queue if 'metric' in r}
    records = {}
    sheets = {}
    hashes = {}
    def add(row, metric, value, page, source='', cell=None):
        slot = row['slot_id']
        symbol, _, end, fq, _ = slot.split('-')
        row_audit = audit[slot, metric]
        source_sha = row['source_sha256']
        if (row_audit['basis']!='consolidated' or row_audit['source_sha256'] != source_sha
            or row_audit['period_end'] != row['period_end'] or (slot, metric) in records):
            raise ValueError(f'Lineage or key mismatch at {slot}/{metric}')
        local = folder / Path(row['source_path']).name
        if local.exists() and local not in hashes:
            hashes[local] = sha256(local.read_bytes()).hexdigest()
        if local in hashes and hashes[local] != source_sha:
            raise ValueError(f'Source hash differs at {slot}')
        value = Decimal(value)
        if row['unit'] == 'INR million':
            value /= 10
        elif row['unit'] != 'INR crore':
            raise ValueError('Unknown source unit')
        if not value.is_finite() or value*100 != (value*100).to_integral_value():
            raise ValueError('Unexpected decimal precision')
        data = dict(ticker=symbol,metric=metric,period=f'FY{end}'+('' if fq=='FY' else ' '+fq),
                    value=float(value),unit='INR crore',basis='consolidated',periodEnd=row['period_end'],
                    scope=row['operations_scope'],slot=slot,page=page,id=row_audit['evidence_id'],
                    sha256=source_sha,flags=row_audit['hold_reasons'],sourceUnit=row['unit'])
        if source:
            data['sourceRow']=source
        if cell:
            data['cell']=cell
            if local.exists():
                import openpyxl
                sheet,address = cell.split('!')
                if (local,sheet) not in sheets:
                    wb = openpyxl.load_workbook(local, read_only=True, data_only=True)
                    sheets[local,sheet] = {c.coordinate: c.value for row in wb[sheet] for c in row if c.value is not None}
                    wb.close()
                cells = sheets[local,sheet]
                label = cells[row['locator']['label_cell']]
                if Decimal(str(cells[address])) != value or not label.strip().lower().startswith(metric.replace('_',' ').replace('profit for period','profit for the period')):
                    raise ValueError(f'Workbook mismatch at {slot}, {cell}')
                data['sourceRow'] = f'{label.strip()} {value}'
                data['cellVerified'] = True
        if slot in ('HDFCBANK-2023-24-Q1-QR', 'HDFCBANK-2023-24-Q2-QR'):
            data['sourceUnit']='INR lakh'
        elif slot.startswith('MARUTI-'):
            data['sourceUnit']='INR million'
        records[slot,metric] = data
    for a in annual:
        add(a, a['metric'], a['current_source_value'], a['pdf_page'], a['source_text_line'])
    for r in review:
        key = Path(r['annual_source_path']).stem,r['metric']
        data = records[key]
        if (Decimal(str(data['value'])) != Decimal(r['annual_value_crore'])
            or data['page'] != r['annual_pdf_page'] or len(r['quarters']) != 4):
            raise ValueError(f'Annual record disagreement at {key}')
        for q in r['quarters']:
            loc = q['locator']
            cell = f"{loc['sheet']}!{loc['value_cell']}" if loc['format']=='xlsx' else None
            add(q,r['quarter_metric'],q['value'],loc.get('pdf_page'),cell=cell)
    if len(records)!=285 or len({s for s,m in records})!=75:
        raise ValueError('Incomplete original dataset')
    return list(records.values())


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path,nargs='?',default=ROOT.parent/'inputs')
    p.add_argument('--out',type=Path,default=ROOT/'data'/'financial.json')
    args=p.parse_args()
    records=build(args.folder)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
    print(f"{len(records)} normalized records, {sum(bool(r['flags']) for r in records)} flagged for review")
