"""Extract HUL segment, balance sheet and cash flow candidate cells from local raw JSONL.
Retain source labels and hierarchy; never approve or merge comparative records.
"""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from extract_hul_structured import ROOT, coord, digest, norm, numeric, period

VERSION='hul-other-v2'

# Narrow, checksum-bound exceptions from visual review of the uploaded PDF companions.
# These establish candidate unit evidence, not factual approval.
UNIT_REVIEWS = {
    ('HINDUNILVR-2023-24-Q3-QR','Segmental Standalone'): {
        'xlsx_sha256':'b011a5366f770b69073aea21110e0c30e0cf43b5eecb2ef29a20004a5407ad85',
        'pdf_sha256':'d78e070f3309777159512f2a743b813958c8fbc296af743de2142a579db6b2ea',
        'pdf_pages':[5], 'method':'explicit_companion_pdf_header',
        'note':'PDF page 5 explicitly states Rs in Crores; matching standalone segment table and current quarter anchors.',
        'anchors':[('G18','Total Segment Revenue','D18','15188'),('G29','Total Profit Before Tax','D29','3432'),('G37','Total Assets','D37','75724')],
    },
    ('HINDUNILVR-2023-24-Q4-QR','Segmental Consolidated'): {
        'xlsx_sha256':'c58e974f939a24068b672626da7911b02b37fd63d0fa5db6afb569b312cf1e16',
        'pdf_sha256':'b63b98509d1e7eeb16037987953e9c35fcb5c841d9ce25ff4fff7f6864ce8e24',
        'pdf_pages':[9,10,11], 'method':'inferred_cross_statement_unit',
        'note':'PDF page 10 omits unit. Page 9 explicitly uses Rs in Crores and matches current-quarter and annual profit before tax (3419, 13926); page 11 explicitly uses Rs in Crores and matches both year-end assets (78499, 73087). Prior-year PBT differs by 1 crore between pages 9 and 10; retain as-reported values and review, never silently reconcile. Unit remains inferred pending review.',
        'anchors':[('F27','Total Profit Before Tax','C27','3419'),('F27','Total Profit Before Tax','I27','13926'),('F35','Total Assets','C35','78499'),('F35','Total Assets','D35','73087')],
    },
}

def reviewed_unit(meta, cells, source, root):
    review=UNIT_REVIEWS.get((source['slot_id'],meta['sheet']))
    if review is None or root is None or source['sha256']!=review['xlsx_sha256']:
        raise ValueError('Missing INR crore header; no matching reviewed companion')
    pdf_path=Path(source['path']).parent.parent/'quarterly_results'/(source['slot_id']+'.pdf')
    if not (root/pdf_path).is_file() or digest(root/pdf_path)!=review['pdf_sha256']:
        raise ValueError('Missing INR crore header; companion PDF checksum mismatch or missing')
    for label_cell,label,value_cell,value in review['anchors']:
        if norm(cells.get(coord(label_cell),{}).get('value',''))!=norm(label) or numeric(cells.get(coord(value_cell),{}))!=value:
            raise ValueError('Missing INR crore header; reviewed anchor mismatch')
    return {**review,'pdf_path':str(pdf_path),'unit':'INR crore','review_status':'candidate_unit_evidence_pending_fact_review'}


def kind_basis(name):
    m=re.fullmatch(r'(segment(?:al)?|balance sheet|bl|cash flow) (standalone|consolidated)', norm(name))
    if not m: return None
    return ('segment' if m[1].startswith('segment') else 'cash_flow' if m[1]=='cash flow' else 'balance_sheet',m[2])

def point(p):
    d=date.fromisoformat(p['period_end'])
    return dict(p,duration_months=0,period={3:'Q4',6:'Q1',9:'Q2',12:'Q3'}[d.month],period_kind='point_in_time')

def dated_header(text, audit, kind):
    n=norm(text); m=re.fullmatch(r'(as at|six months ended|year ended)\s+(\d{1,2}(?:st|nd|rd|th)?\s+\w+),?\s+(20\d{2})',n)
    if not m: raise ValueError('Unrecognized date header')
    if (m[1]=='as at')!=(kind=='balance_sheet'): raise ValueError('Wrong duration for statement')
    p=period(('quarter ended' if m[1]=='as at' else m[1])+' '+m[2]+' '+audit,int(m[3]))
    return point(p) if kind=='balance_sheet' else dict(p,period_kind='duration')

def parse_sheet(meta, rows, source, root=None):
    kind,basis=kind_basis(meta['sheet']); cells={coord(c['cell']):c for r in rows for c in r['cells']}
    merges=[(coord(x.split(':')[0]),coord(x.split(':')[-1])) for x in meta['merged_ranges']]
    def get(r,c): return cells.get((r,c),{})
    def header(r,c):
        if get(r,c): return get(r,c)
        for (r1,c1),(r2,c2) in merges:
            if r1<=r<=r2 and c1<=c<=c2: return get(r1,c1)
        return {}
    def unique(items, msg):
        if len(items)!=1: raise ValueError(msg)
        return items[0]
    def txt(cell):return norm(cell.get('value',''))
    expected=str(source['expected_period_end'])[:10]
    marker={'segment':'segment wise','balance_sheet':'balance sheet','cash_flow':'statement of cash flows'}[kind]
    headings=[(r,c,v) for (r,c),v in cells.items() if r<=20 and marker in txt(v) and re.search(r'\b'+basis+r'\b',txt(v))]
    tr,tc,title=unique(headings,'Missing/ambiguous statement title')
    unit_headers=[v['cell'] for (r,c),v in cells.items() if tr<=r<=tr+4 and re.search(r'rs\.?\s+in\s+crores',txt(v))]
    unit_evidence=None if unit_headers else reviewed_unit(meta,cells,source,root)
    periods={}
    if kind=='segment':
        hr,lc=unique([(r,c) for (r,c),v in cells.items() if txt(v)=='particulars'],'Missing/ambiguous particulars')
        yr,ys=unique([(r,[(c,int(v['value'])) for (rr,c),v in cells.items() if rr==r and c!=lc and numeric(v) is not None and 2020<=v['value']<=2030 and int(v['value'])==v['value']]) for r in range(hr+1,hr+5) if sum(rr==r and c!=lc and numeric(v) is not None and 2020<=v['value']<=2030 and int(v['value'])==v['value'] for (rr,c),v in cells.items())>=4],'Ambiguous year header')
        for c,y in ys:
            anchors={v['cell']:v['value'] for r in range(yr-3,yr) if (v:=header(r,c)) and isinstance(v['value'],str)}
            p=period(' '.join(anchors.values()),y);periods[c]=dict(p,period_kind='duration',header_cells=list(anchors)+[get(yr,c)['cell']])
        if not any(p['period_end']==expected and p['duration_months']==3 for p in periods.values()):raise ValueError('Missing current quarter')
    else:
        hdr=[(r,c,v) for (r,c),v in cells.items() if tr<r<tr+6 and re.match(r'^(as at|six months ended|year ended)\b',txt(v))]
        if len(hdr)!=2 or len({r for r,c,v in hdr})!=1: raise ValueError('Expected two date columns')
        yr=hdr[0][0]
        for r,c,v in hdr:
            a=header(r-1,c);audit=txt(a) if txt(a) in ('audited','unaudited') else 'unaudited' if 'unaudited' in txt(title) else 'audited' if 'audited' in txt(title) else ''
            p=dated_header(v['value'],audit,kind);periods[c]=dict(p,header_cells=[v['cell']]+([a['cell']] if txt(a) in ('audited','unaudited') else [title['cell']]))
        if not any(p['period_end']==expected for p in periods.values()):raise ValueError('Missing current filing date')
        marker='assets' if kind=='balance_sheet' else 'cash flows from operating activities:'
        _,lc=unique([(r,c) for (r,c),v in cells.items() if r>yr and txt(v)==marker],'Ambiguous label column')
    if len({(p['period_end'],p['duration_months']) for p in periods.values()})!=len(periods):raise ValueError('Duplicate original period columns')
    facts=[];skips=Counter();section=[];ended=False
    for r in sorted({r for r,c in cells if r>yr}):
        label=get(r,lc); n=txt(label); values=[(c,get(r,c),numeric(get(r,c))) for c in periods]
        has=any(v is not None for c,x,v in values)
        if not n:
            if has:skips['unlabelled_numeric_row']+=1
            continue
        if n.startswith(('note:','notes:','registered office')):break
        if kind=='segment':
            if not has and (n.startswith(('segment revenue','segment results','segment assets','segment liabilities','unallocable items'))): section=[n]
        elif kind=='balance_sheet':
            if n in ('assets','equity and liabilities'):section=[n]
            elif n in ('non-current assets','current assets','equity','liabilities','non-current liabilities','current liabilities'):section=section[:1]+[n]
            elif n in ('financial assets','financial liabilities'):section=section[:2]+[n]
            elif n.startswith('- trade payables') and not has:section=section[:3]+[n]
            elif re.fullmatch(r'total\s*-?\s*(assets|equity and liabilities)',n):section=section[:1]
            elif n.startswith('-') and has:section=section[:3]
            elif not n.startswith('total outstanding dues'):section=section[:2]
        else:
            if n.startswith('cash flows from ') and not has:section=[n.rstrip(':')]
            elif n.startswith('net ') and 'cash and cash equivalents' in n:section=['cash reconciliation']
            elif not has and n.startswith('adjustments for'):section=section[:1]+[n]
            elif n.startswith(('cash generated','cash flows generated','net cash flows','taxes paid')):section=section[:1]
        if not has:continue
        if not section:skips['unclassified_numeric_row']+=1;continue
        if kind=='segment' and not section[0].startswith(('segment revenue','segment results','segment assets','segment liabilities','unallocable items')):skips['unclassified_numeric_row']+=1;continue
        measurement_role='reported_value'
        if kind=='cash_flow' and 'cash and cash equivalents at the beginning of the' in n:measurement_role='opening_balance'
        elif kind=='cash_flow' and 'cash and cash equivalents at the end of the' in n:measurement_role='closing_balance'
        for c,cell,val in values:
            if val is None:skips['missing_or_non_numeric']+=1;continue
            p=periods[c]; effective=point(p) if kind=='segment' and section[0] in ('segment assets','segment liabilities') else p
            payload={'ticker':'HINDUNILVR','slot_id':source['slot_id'],'source_sha256':source['sha256'],'source_path':source['path'], 'sheet':meta['sheet'],'statement_type':kind,'basis':basis,'raw_label':label['value'],'section_path':list(section),'label_cell':label['cell'],'value_cell':cell['cell'],'value':val,'unit':'INR crore','metric_mapping_status':'pending','measurement_role':measurement_role,'operations_scope':'as_reported_pending_review',**effective,'original_column_period':p,'source_expected_period_end':expected,'status':'candidate_pending_review','approved_for_ingestion':False}
            if unit_evidence:payload['unit_evidence']=unit_evidence
            payload['candidate_id']=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest();facts.append(payload)
        if (kind=='segment' and n in ('total liabilities','total segment liabilities')) or (kind=='balance_sheet' and re.fullmatch(r'total\s*-?\s*equity and liabilities',n)) or (kind=='cash_flow' and re.fullmatch(r'cash and cash equivalents at the end of the (year|period)',n)):
            ended=True;break
    if not ended or not facts:raise ValueError('Missing terminal statement total or no candidate facts')
    return facts,dict(skips)

def parse_records(records, root=None):
    source=records[0]
    if source.get('kind')!='source' or source.get('ticker')!='HINDUNILVR' or source.get('format')!='xlsx':raise ValueError('Unexpected source')
    rows=defaultdict(list); facts=[];reports=[]
    for r in records:
        if r['kind']=='worksheet_row':rows[r['sheet']].append(r)
    for meta in (r for r in records if r['kind']=='worksheet'):
        name=meta['sheet'];k=kind_basis(name)
        if not k: reports.append({'sheet':name,'status':'income_already_extracted' if norm(name) in ('sebi standalone','sebi consolidated') else 'unrecognized_sheet'});continue
        try:
            f,s=parse_sheet(meta,rows[name],source,root);facts.extend(f);reports.append({'sheet':name,'type':k[0],'status':'candidate_extracted','candidate_count':len(f),'skips':s, 'unit_evidence_method':f[0].get('unit_evidence',{}).get('method','explicit_workbook_header')})
        except (ValueError,TypeError,KeyError) as e:reports.append({'sheet':name,'type':k[0],'status':'quarantined','reason':str(e)})
    return facts,reports

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable source terms permit local processing')
    root=a.root.resolve();raw=root/'data/processed/extraction/corpus_raw_v1';out=root/'data/processed/extraction/hul_other_v2';out.mkdir(parents=True,exist_ok=True)
    facts=[];reviews=[]
    for m in json.loads((raw/'manifest_all.json').read_text()):
        if m['ticker']!='HINDUNILVR' or m['format']!='xlsx':continue
        try:
            if m['status']!='extracted_pending_review' or digest(root/m['path'])!=m['sha256'] or digest(root/m['output'])!=m['output_sha256']:raise ValueError('Source/raw extraction checksum or status mismatch')
            records=[json.loads(line) for line in (root/m['output']).read_text().splitlines()]
            if any(records[0].get(k)!=m[k] for k in ('slot_id','sha256','path','ticker','format')):raise ValueError('Raw source metadata mismatch')
            f,r=parse_records(records,root);facts.extend(f);reviews.append({'slot_id':m['slot_id'],'sheets':r});print(m['slot_id'],len(f),'candidates',[(s['sheet'],s.get('reason')) for s in r if s['status']=='quarantined'],flush=True)
        except (ValueError,KeyError,OSError) as exc:reviews.append({'slot_id':m['slot_id'],'error':str(exc)})
    sheets=[s for r in reviews for s in r.get('sheets',[])];summary={'version':VERSION,'workbooks':len(reviews),'workbook_errors':sum('error' in r for r in reviews),'sheet_status':dict(Counter(s['status'] for s in sheets)),'candidate_facts':len(facts),'by_type':dict(Counter(f['statement_type'] for f in facts)),'by_basis':dict(Counter(f['basis'] for f in facts)),'by_period_kind':dict(Counter(f['period_kind'] for f in facts)),'unit_evidence_records':dict(Counter(f.get('unit_evidence',{}).get('method','explicit_workbook_header') for f in facts)),'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    for name,obj in [('candidate_facts',facts),('sheet_review',reviews),('summary',summary)]: (out/(name+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(summary,indent=2));print('Output:',out.relative_to(root))
if __name__=='__main__':main()
