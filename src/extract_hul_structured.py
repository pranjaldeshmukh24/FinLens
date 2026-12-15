"""Normalize selected HUL income statement cells from checksum-bound raw extraction.
Candidate facts only; no cloud, LLM or automatic approval.
"""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'hul-income-v1'
METRICS = {'sale of products':'sale_of_products', 'sale of services':'sale_of_services',
 'other operating revenue':'other_operating_revenue','other income':'other_income',
 'total income':'total_income','total expenses':'total_expenses',
 'cost of materials consumed':'cost_of_materials_consumed', 'purchases of stock-in-trade':'purchases_of_stock_in_trade',
 'employee benefits expense':'employee_benefits_expense','finance costs':'finance_costs',
 'depreciation and amortisation expense':'depreciation_and_amortisation_expense',
 'advertising and promotion':'advertising_and_promotion',
 'profit before tax':'profit_before_tax','profit before tax from continuing operations':'profit_before_tax_continuing',
 'profit before exceptional items and tax':'profit_before_exceptional_items_and_tax'}
MONTHS = {'march':3,'june':6,'september':9,'december':12}


def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def norm(value): return ' '.join(str(value).lower().split())


def coord(s):
    m=re.fullmatch(r'([A-Z]+)([1-9]\d*)',s)
    if not m: raise ValueError(f'Bad coordinate {s}')
    c=0
    for a in m[1]: c=c*26+ord(a)-64
    return int(m[2]),c


def numeric(cell):
    if not cell or cell.get('data_type')!='n' or isinstance(cell.get('value'),bool): return None
    if not isinstance(cell.get('value'),(int,float)): return None
    try: v=Decimal(str(cell['value']))
    except InvalidOperation: return None
    return format(v,'f') if v.is_finite() else None


def metric(label):
    label=norm(label)
    if label in METRICS: return METRICS[label]
    label=re.sub(r'\s*\([^()]*\)\s*$','',label).strip()
    if re.fullmatch(r'profit for the period(?:\s*/\s*year)?',label): return 'profit_for_period'
    if re.fullmatch(r'profit (?:after tax|for the period(?:\s*/\s*year)?) from continuing operations',label): return 'profit_continuing_operations'
    return None


def period(header, year):
    h=norm(header)
    kinds=[(k,d) for k,d in [('quarter ended',3),('six months ended',6),('nine months ended',9),('year ended',12)] if k in h]
    matches=set((int(d),MONTHS[m]) for d,m in re.findall(r'(\d{1,2})(?:st|nd|rd|th)?\s+(march|june|september|december)\b',h))
    if len(kinds)!=1 or len(matches)!=1: raise ValueError(f'Ambiguous period header: {h}')
    day,month=matches.pop(); months=kinds[0][1]; end=date(year,month,day)
    if day!={3:31,6:30,9:30,12:31}[month] or (months in (6,9,12) and month!={6:9,9:12,12:3}[months]): raise ValueError('Unexpected fiscal period end')
    startyear=year-1 if month==3 else year
    fy=f'{startyear}-{(startyear+1)%100:02d}'
    return {'period_end':end.isoformat(),'duration_months':months,'fy':fy,'period':{6:'H1',9:'9M',12:'FY'}.get(months, {6:'Q1',9:'Q2',12:'Q3',3:'Q4'}[month]),'audit_status':'unaudited' if 'unaudited' in h else 'audited' if 'audited' in h else 'unknown'}


def parse_sheet(meta, rows, source):
    name=meta['sheet']; basis=norm(name).removeprefix('sebi ')
    if basis not in ('standalone','consolidated'): raise ValueError('Unexpected statement name')
    cells={coord(c['cell']):c for row in rows for c in row['cells']}
    def text(r,c): return str(cells.get((r,c),{}).get('value',''))
    merges=[(coord(x.split(':')[0]),coord(x.split(':')[-1])) for x in meta['merged_ranges']]
    def header_cell(r,c):
        if (r,c) in cells: return cells[r,c]
        for (r1,c1),(r2,c2) in merges:
            if r1<=r<=r2 and c1<=c<=c2: return cells.get((r1,c1),{})
        return {}
    labels=[(r,c) for (r,c),v in cells.items() if norm(v['value'])=='particulars']
    if len(labels)!=1: raise ValueError('Expected exactly one Particulars header')
    hr,lc=labels[0]
    headings=[norm(v['value']) for (r,c),v in cells.items() if r<hr and 'financial results' in norm(v['value'])]
    if len(headings)!=1 or not headings[0].startswith(basis): raise ValueError('Statement basis/header mismatch')
    if not any(re.search(r'rs\.?\s+in\s+crores',norm(v['value'])) for (r,c),v in cells.items() if r<hr): raise ValueError('Missing INR crore unit header')
    year_rows=[]
    for r in range(hr+1,hr+5):
        ys=[(c,int(v['value'])) for (rr,c),v in cells.items() if rr==r and c!=lc and numeric(v) is not None and 2020<=v['value']<=2030 and int(v['value'])==v['value']]
        if len(ys)>=4: year_rows.append((r,ys))
    if len(year_rows)!=1: raise ValueError('Ambiguous year header')
    yr,ys=year_rows[0]; periods={}
    for c,y in sorted(ys):
        entries=[header_cell(r,c) for r in range(yr-3,yr)]
        # Vertical merges repeat the same anchor; dedup by coordinate, not by text.
        anchors={e['cell']:e['value'] for e in entries if e and isinstance(e.get('value'),str)}
        p=period(' '.join(anchors.values()),y)
        p['header_cells']=list(anchors)+[cells[yr,c]['cell']]
        periods[c]=p
    expected=str(source['expected_period_end'])[:10]
    if not any(p['period_end']==expected and p['duration_months']==3 for p in periods.values()): raise ValueError('No matching current quarter header')
    if len({(p['period_end'],p['duration_months']) for p in periods.values()})!=len(periods): raise ValueError('Duplicate period headers')
    facts=[]; skips=Counter(); scope='as_reported_unspecified'; seen=set()
    for r in sorted({r for r,c in cells if r>yr}):
        label=text(r,lc); n=norm(label)
        if n.startswith('other comprehensive income') or n.startswith('earnings per equity share'): break
        if n in ('continuing operations','discontinued operations'):
            scope=n.replace(' ','_'); continue
        m=metric(label)
        if not m: continue
        if m=='profit_for_period': row_scope='total_as_reported'
        elif m.endswith('_continuing') or m=='profit_continuing_operations': row_scope='continuing_operations'
        else: row_scope=scope
        if (m,row_scope) in seen: raise ValueError(f'Duplicate metric/scope {m}/{row_scope}')
        seen.add((m,row_scope))
        for c,p in periods.items():
            v=cells.get((r,c)); val=numeric(v)
            if val is None: skips['missing_or_non_numeric']+=1; continue
            payload={'ticker':'HINDUNILVR','slot_id':source['slot_id'],'source_sha256':source['sha256'],'source_path':source['path'],
              'sheet':name,'basis':basis,'metric':m,'raw_label':label,'label_cell':cells[r,lc]['cell'],'value_cell':v['cell'],'value':val,
              'unit':'INR crore','operations_scope':row_scope,**p,'source_expected_period_end':expected,'status':'candidate_pending_review','approved_for_ingestion':False}
            payload['candidate_id']=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
            facts.append(payload)
    if not facts: raise ValueError('No selected financial facts')
    return facts,dict(skips)


def parse_records(records):
    source=records[0]
    if source.get('kind')!='source' or source.get('ticker')!='HINDUNILVR' or source.get('format')!='xlsx': raise ValueError('Unexpected source metadata')
    metas={r['sheet']:r for r in records if r['kind']=='worksheet'}; rows=defaultdict(list)
    for r in records:
        if r['kind']=='worksheet_row': rows[r['sheet']].append(r)
    facts=[]; report=[]
    for name,meta in metas.items():
        if norm(name) not in ('sebi standalone','sebi consolidated'):
            report.append({'sheet':name,'status':'deferred_sheet_type'}); continue
        try:
            f,s=parse_sheet(meta,rows[name],source); facts.extend(f); report.append({'sheet':name,'status':'candidate_extracted','candidate_count':len(f),'skips':s})
        except (ValueError,KeyError,TypeError) as exc: report.append({'sheet':name,'status':'quarantined','reason':str(exc)})
    return facts,report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true'); a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable source terms permit local processing')
    root=a.root.resolve(); raw=root/'data/processed/extraction/corpus_raw_v1'; out=root/'data/processed/extraction/hul_structured_v1';out.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((raw/'manifest_all.json').read_text()); results=[]; facts=[]
    for m in manifest:
        if m['ticker']!='HINDUNILVR' or m['format']!='xlsx':continue
        try:
            if m['status']!='extracted_pending_review' or digest(root/m['path'])!=m['sha256'] or digest(root/m['output'])!=m['output_sha256']:raise ValueError('Source or raw extraction checksum/status mismatch')
            records=[json.loads(line) for line in (root/m['output']).read_text().splitlines()]
            if any(records[0].get(k)!=m[k] for k in ('slot_id','sha256','path','ticker','format')):raise ValueError('Raw source metadata mismatch')
            f,r=parse_records(records);facts.extend(f); results.append({'slot_id':m['slot_id'],'sheets':r});print(m['slot_id'],len(f),'candidates',[(s['sheet'],s.get('reason')) for s in r if s['status']=='quarantined'],flush=True)
        except (ValueError,KeyError,OSError,AssertionError) as exc:results.append({'slot_id':m['slot_id'],'error':str(exc)})
    ss=Counter(s['status'] for r in results for s in r.get('sheets',[])); summary={'version':VERSION,'workbooks':len(results),'workbook_errors':sum('error' in r for r in results),'sheet_status':dict(ss),'candidate_facts':len(facts),'by_basis':dict(Counter(f['basis'] for f in facts)),'by_duration_months':dict(Counter(f['duration_months'] for f in facts)),'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    for name,data in [('candidate_facts.json',facts),('sheet_review.json',results),('summary.json',summary)]: (out/name).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(summary,indent=2)); print('Output:',out.relative_to(root))

if __name__=='__main__':main()
