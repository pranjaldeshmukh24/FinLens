"""Map selected Reliance quarterly consolidated income rows, local candidates only.
This deliberately narrow template is not a general PDF table parser.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'reliance-income-mapping-v1'
MONTH = {'mar':3,'jun':6,'sep':9,'dec':12}
DAY = {3:31,6:30,9:30,12:31}
DATE = re.compile(r"(\d{1,2})(?:st|nd|rd|th)?\s+(Mar|Jun|Sep|Dec)\s*['’‘]\s*(\d{2})(?!\d)", re.I)
NUMBER = re.compile(r'(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?')
METRICS = {
    'value of sales & services (revenue)':'gross_sales_and_services',
    'less: gst recovered':'gst_recovered',
    'revenue from operations':'revenue_from_operations',
    'other income':'other_income',
    'total income':'total_income',
    'total expenses':'total_expenses',
    'finance costs':'finance_costs',
    'profit before tax':'profit_before_tax',
    'profit before tax from continuing operations':'profit_before_tax_continuing',
    'profit after tax':'profit_after_tax_as_reported',
    'profit from continuing operations':'profit_continuing_operations',
    'profit for the period':'profit_for_period',
}
REQUIRED = {'gross_sales_and_services','gst_recovered','revenue_from_operations','other_income','total_income'}

def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def norm(s): return ' '.join(s.lower().split())

def period_end(y,m): return date(y,m,DAY[m])

def fiscal(end,months):
    y=end.year-(end.month==3)
    return {'period_end':end.isoformat(),'duration_months':months,'fy':f'{y}-{(y+1)%100:02d}',
            'period':{6:'H1',9:'9M',12:'FY'}.get(months,{6:'Q1',9:'Q2',12:'Q3',3:'Q4'}[end.month])}

def expected_columns(fy,q):
    start=int(fy[:4]); month={1:6,2:9,3:12,4:3}[q]; y=start+(q==4)
    end=period_end(y,month); prev=period_end(y if q!=1 else y, {1:3,2:6,3:9,4:12}[q])
    if q==4: prev=period_end(y-1,12)
    old=period_end(y-1,month)
    cols=[fiscal(d,3) for d in (end,prev,old)]
    if q in (2,3): cols.extend(fiscal(d,q*3) for d in (end,old))
    if q==4: cols.extend(fiscal(d,12) for d in (end,old))
    else: cols.append(fiscal(period_end(start,3),12))
    return cols

def strict_value(token):
    raw=token.replace('−','-'); negative=False
    if raw.startswith('(') and raw.endswith(')'): raw=raw[1:-1]; negative=True
    elif raw.startswith('-'): raw=raw[1:]; negative=True
    if not NUMBER.fullmatch(raw): return None
    value=Decimal(raw.replace(',','')); return format(-value if negative else value,'f')

def parse_header(lines,fy,q):
    cols=expected_columns(fy,q)
    text=[norm(l['text']) for l in lines]
    heads=[i for i,t in enumerate(text) if re.search(r'\b(?:un)?audited consolidated financial results for the quarter\b',t)]
    if not heads: return None
    if len(heads)!=1: raise ValueError('Ambiguous consolidated statement headings')
    i=heads[0]
    if not any('reliance industries limited' in t for t in text[:i+1]): raise ValueError('Company heading missing')
    expected=date.fromisoformat(cols[0]['period_end']); full=expected.strftime('%B').lower()
    if not re.search(rf'\b{expected.day}(?:st|nd|rd|th)?\s+{full},?\s+{expected.year}\b',text[i]):
        raise ValueError('Filing heading does not match expected current period')
    window=text[i+1:i+13]; unit=[t for t in window if re.search(r'\bcrore\b.*per share data and ratios',t)]
    if len(unit)!=1: raise ValueError('Explicit crore header missing or ambiguous')
    group=' '.join(window)
    needed=['quarter ended','year ended']+({2:['half year ended'],3:['nine months ended']}.get(q,[]))
    if not all(s in group for s in needed): raise ValueError('Expected period groups missing')
    header_candidates=[]
    for j in range(i+1,min(i+13,len(lines))):
        original=lines[j]['text']; matches=list(DATE.finditer(original))
        if matches:
            if DATE.sub('',original).strip(): raise ValueError('Unexpected date row content')
            ds=[period_end(2000+int(m[3]),MONTH[m[2].lower()[:3]]) for m in matches]
            if any(d.day!=int(m[1]) for d,m in zip(ds,matches)): raise ValueError('Unexpected date day')
            header_candidates.append((j,[d.isoformat() for d in ds]))
    if len(header_candidates)!=1 or header_candidates[0][1]!=[p['period_end'] for p in cols]:
        raise ValueError('Date columns missing, ambiguous or out of order')
    j=header_candidates[0][0]
    if not any('particulars' in t for t in text[i+1:j]): raise ValueError('Particulars header missing')
    return j,cols,{'statement_header':lines[i]['text'],'unit_header':unit[0], 'date_header':lines[j]['text'],'period_group_headers':[lines[k]['text'] for k in range(i+1,j) if 'ended' in text[k]]}

def row_box(line): return [round(float(line[k]),3) for k in ('x0','top','x1','bottom')]

def parse_page(lines,fy,q):
    header=parse_header(lines,fy,q)
    if header is None: return None
    j,cols,evidence=header; rows={}; rejected=[]
    for line in lines[j+1:]:
        text=norm(line['text'])
        if text.startswith('other comprehensive income'): break
        for label,metric in METRICS.items():
            if not text.startswith(label+' '): continue
            rest=text[len(label):].strip().split()
            # A longer legitimate label is not a match for a shorter metric.
            if not rest or re.match(r'[a-z]',rest[0]): continue
            values=[strict_value(t) for t in rest]
            if len(rest)!=len(cols) or None in values:
                rejected.append({'metric':metric,'raw_line':line['text'],'reason':'ambiguous_or_missing_numeric_columns'}); break
            if metric in rows: raise ValueError('Duplicate metric row: '+metric)
            rows[metric]={'raw_label':line['text'][:len(label)],'raw_line':line['text'],'bbox_pt':row_box(line),'values':values,'tokens':rest}; break
    if not REQUIRED.issubset(rows): raise ValueError('Missing required core financial rows')
    checks=[]
    for col in range(len(cols)):
        val=lambda m: Decimal(rows[m]['values'][col])
        for name,left,right in [('gross_less_gst',val('gross_sales_and_services')-val('gst_recovered'),val('revenue_from_operations')),('revenue_plus_other',val('revenue_from_operations')+val('other_income'),val('total_income'))]:
            diff=left-right
            checks.append({'column':col+1,'check':name,'difference_inr_crore':format(diff,'f'),'status':'exact' if diff==0 else 'review'})
    return {'columns':cols,'header_evidence':evidence,'rows':rows,'rejected_rows':rejected,'arithmetic_checks':checks}

def map_document(path,fy,q):
    matches=[]; failures=[]
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            try:
                # Cheap heading filter first, then line coordinates for matching pages.
                text=page.extract_text() or ''
                if 'consolidated financial results for the quarter' not in norm(text): continue
                if not re.search(r'\brevenue from operations\b',norm(text)): continue
                try:
                    r=parse_page(page.extract_text_lines(return_chars=False),fy,q)
                    if r is not None: matches.append((page.page_number,r))
                except ValueError as exc: failures.append({'pdf_page':page.page_number,'reason':str(exc)})
            finally: page.close()
    if len(matches)!=1 or failures:
        raise ValueError(f'Expected one unambiguous table: matches={len(matches)}, rejected={failures}')
    return matches[0]

def make_candidates(slot,path,sha,page,table):
    result=[]
    for metric,row in table['rows'].items():
        for i,col in enumerate(table['columns']):
            flags=['period_and_numeric_alignment_pending_visual_validation']
            if metric in ('profit_after_tax_as_reported','profit_before_tax'): flags.append('profit_definition_reconciliation_pending')
            if any(c['status']=='review' and c['column']==i+1 for c in table['arithmetic_checks']): flags.append('arithmetic_mismatch_review')
            r={'ticker':'RELIANCE','slot_id':slot,'source_sha256':sha,'source_path':str(path),
               'pdf_page':page,'row_bbox_pt_top_origin':row['bbox_pt'],'column_index':i+1,'raw_line':row['raw_line'],
               'raw_token':row['tokens'][i],'raw_label':row['raw_label'],'basis':'consolidated','metric':metric,
               'value':row['values'][i],'unit':'INR crore','operations_scope':'continuing_operations' if metric.endswith('_continuing') or metric=='profit_continuing_operations' else 'as_reported_unspecified',
               **col,'header_evidence':table['header_evidence'],'flags':flags,'status':'candidate_pending_review','approved_for_ingestion':False}
            r['candidate_id']=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest();result.append(r)
    return result

def main():
    from audit_corpus_inventory import load_manifest,expected_path
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--local-use-confirmed',action='store_true'); a=ap.parse_args()
    if not a.local_use_confirmed: ap.error('Confirm applicable source terms permit local processing')
    root=a.root.resolve();rows=load_manifest(root/'data/corpus_manifest_p0_v1.csv'); raw=json.loads((root/'data/processed/extraction/corpus_raw_v1/manifest_all.json').read_text()); manifest={r['slot_id']:r for r in raw if r['format']=='pdf'}
    out=root/'data/processed/extraction/reliance_income_v1';out.mkdir(parents=True,exist_ok=True);results=[];facts=[]
    for row in rows:
        if row['Ticker']!='RELIANCE' or row['Period']=='FY':continue
        slot=row['Slot ID'];path=expected_path(root,row)
        try:
            entry=manifest[slot];sha=digest(path)
            if entry['status']!='extracted_pending_review' or entry['path']!=str(path.relative_to(root)) or entry['sha256']!=sha: raise ValueError('Source hash/path/status mismatch; review raw manifest')
            page,table=map_document(path,row['FY'],int(row['Period'][1:]))
            if digest(path)!=sha: raise ValueError('Source changed during mapping')
            records=make_candidates(slot,path.relative_to(root),sha,page,table); facts.extend(records)
            rec={'slot_id':slot,'source_sha256':sha,'pdf_page':page,'status':'candidate_extracted','candidate_count':len(records),'table':table}
        except Exception as exc: rec={'slot_id':slot,'status':'quarantined','reason':str(exc)}
        results.append(rec);print(slot,rec['status'],rec.get('candidate_count',0),rec.get('reason',''),flush=True)
    checks=Counter(c['status'] for r in results for c in r.get('table',{}).get('arithmetic_checks',[]))
    summary={'version':VERSION,'documents':len(results),'status':dict(Counter(r['status'] for r in results)),'candidate_facts':len(facts),'by_metric':dict(Counter(f['metric'] for f in facts)),'arithmetic_checks':dict(checks),'verified_facts':0,'identity_verified':0,'cloud_ingestion_allowed':False,'network_calls':0}
    for name,obj in [('candidate_facts.json',facts),('table_review.json',results),('summary.json',summary)]:
        dest=out/name;tmp=dest.with_suffix('.part');tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n');tmp.replace(dest)
    print(json.dumps(summary,indent=2));print('Output:',out.relative_to(root))

if __name__=='__main__':main()
