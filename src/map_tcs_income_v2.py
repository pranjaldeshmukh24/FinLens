"""Conservative TCS quarterly consolidated statement mapper; local candidates only."""
import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path
import pdfplumber
from map_reliance_income import digest, norm, strict_value, fiscal, expected_columns, row_box

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'tcs-income-mapping-v2'
HEAD = re.compile(r'^(?:audited|unaudited) consolidated (?:interim statement of financial results|statement of financial results|financial results)(?:\s*\(.*\))?$', re.I)
MD = re.compile(r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2})\s*,?', re.I)
METRICS = {'revenue from operations':'revenue_from_operations','other income':'other_income','total income':'total_income','employee benefit expenses':'employee_benefit_expenses','cost of equipment and software licences':'equipment_software_costs','finance costs':'finance_costs','depreciation and amortisation expense':'depreciation_amortisation','other expenses':'other_expenses','total expenses':'total_expenses','profit before exceptional items and tax':'profit_before_exceptional_items_and_tax','profit before tax':'profit_before_tax','current tax':'current_tax','deferred tax':'deferred_tax','total tax expense':'total_tax_expense','profit for the year':'profit_for_period','profit for the period':'profit_for_period','profit for the quarter':'profit_for_period','profit for the period / year':'profit_for_period'}
REQUIRED = {'revenue_from_operations','other_income'}
METRICS.update({'profit before exceptional item and tax':'profit_before_exceptional_items_and_tax'})

def parse_dates(a,b):
    matches=list(MD.finditer(a))
    if not matches or MD.sub('',a).strip(): return None
    years=b.split()
    if len(matches)!=len(years) or not all(re.fullmatch(r'20\d{2}',y) for y in years): return None
    return [date(int(y), __import__('datetime').datetime.strptime(m[1],'%B').month, int(m[2])).isoformat() for m,y in zip(matches,years)]

def parse_header(lines,fy,q):
    texts=[norm(x['text']) for x in lines]
    heads=[i for i,t in enumerate(texts) if HEAD.fullmatch(t)]
    if not heads: return None
    if len(heads)!=1: raise ValueError('Ambiguous statement heading')
    i=heads[0]
    if not any('tata consultancy services limited' in t for t in texts[:i+1]): raise ValueError('Company heading missing')
    win=texts[i+1:i+13]
    units=[j for j in range(i+1,min(i+13,len(lines))) if re.fullmatch(r'\(\s*(?:(?:₹|rs\.?|inr|`|\x60)\s*(?:in\s+)?)?crores?\s*\)',texts[j])]
    # Known glyph variants, never treated as explicit INR.
    if not units:
        units=[j for j in range(i+1,min(i+13,len(lines))) if texts[j] in {"(' crore)", '(" crore)', "i' crore)", '~ crore)'}]
    if len(units)!=1: raise ValueError('Missing or ambiguous crore header')
    unit=lines[units[0]]['text']; explicit=bool(re.search(r'₹|\brs\.?\b|\binr\b',unit,re.I))
    dates=[]
    for j in range(i+1,min(i+12,len(lines)-1)):
        d=parse_dates(lines[j]['text'],lines[j+1]['text'])
        if d: dates.append((j,d))
    if len(dates)!=1: raise ValueError('Unrecognized or ambiguous date header')
    j,actual=dates[0]
    groups=' '.join(texts[i+1:j])
    groups=re.sub(r'\b(three|six|nine) month period ended\b',r'\1 months ended',groups)
    if 'three months ended' not in groups: raise ValueError('Three-month header missing')
    cols=expected_columns(fy,q)
    variants=[cols]
    if q!=4: variants.append(cols[:-1])
    good=[]
    for v in variants:
        if [c['period_end'] for c in v]!=actual: continue
        needed={6:'six months ended',9:'nine months ended',12:'year ended'}
        durations={c['duration_months'] for c in v}
        if any((phrase in groups)!=(months in durations) for months,phrase in needed.items()): continue
        good.append(v)
    if len(good)!=1: raise ValueError('Unexpected dates or duration groups')
    return j+1,good[0],{'statement_header':lines[i]['text'],'unit_header':unit,'unit_evidence':'explicit_text' if explicit else 'currency_glyph_missing_visual_review','date_header':lines[j]['text']+' '+lines[j+1]['text'],'period_group_headers':[lines[k]['text'] for k in range(i+1,j) if 'ended' in texts[k]]}

def parse_page(lines,fy,q):
    h=parse_header(lines,fy,q)
    if h is None:return None
    j,cols,evidence=h; rows={}; rejected=[]
    for line in lines[j+1:]:
        text=norm(line['text'])
        if text.startswith(('fina nee costs ', 'cost of equipment and software ii cences ')):
            rejected.append({'raw_line':line['text'],'reason':'corrupted_metric_label'});continue
        if text.startswith('other comprehensive income'):break
        for label,metric in sorted(METRICS.items(),key=lambda x:-len(x[0])):
            if not text.startswith(label+' '):continue
            rest=text[len(label):].strip().split(); vals=[strict_value(t) for t in rest]
            if len(vals)!=len(cols) or None in vals:
                rejected.append({'metric':metric,'raw_line':line['text'],'reason':'ambiguous_or_missing_numeric_columns'});break
            if metric in rows:raise ValueError('Duplicate metric '+metric)
            rows[metric]={'raw_label':line['text'][:len(label)],'raw_line':line['text'],'bbox_pt':row_box(line),'values':vals,'tokens':rest};break
    if not REQUIRED.issubset(rows):raise ValueError('Missing revenue or other income row')
    if 'total_income' not in rows and not any(r.get('metric')=='total_income' for r in rejected): rejected.append({'metric':'total_income','reason':'core_total_missing_or_malformed'})
    checks=[]
    rules=[('revenue_plus_other',('revenue_from_operations','other_income'),'total_income',1),('pbt_less_tax',('profit_before_tax','total_tax_expense'),'profit_for_period',-1),('tax_sum',('current_tax','deferred_tax'),'total_tax_expense',1),('income_less_expenses',('total_income','total_expenses'),'profit_before_exceptional_items_and_tax',-1)]
    for name,(a,b),c,sign in rules:
        if not {a,b,c}.issubset(rows):continue
        for n in range(len(cols)):
            v=lambda m:Decimal(rows[m]['values'][n]);delta=v(a)+sign*v(b)-v(c)
            checks.append({'column':n+1,'check':name,'difference_inr_crore':str(delta),'status':'exact' if delta==0 else 'review'})
    return {'columns':cols,'header_evidence':evidence,'rows':rows,'rejected_rows':rejected,'arithmetic_checks':checks}

def map_document(path,fy,q):
    matches=[]; failures=[]; press_release=False
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            try:
                text=norm(page.extract_text() or '')
                if 'ind as financial statements' in text and 'consolidated statement of profit and loss' in text: press_release=True
                if 'consolidated' not in text or 'revenue from operations' not in text:continue
                try:
                    t=parse_page(page.extract_text_lines(return_chars=False),fy,q)
                    if t is not None:matches.append((page.page_number,t))
                except ValueError as exc: failures.append({'pdf_page':page.page_number,'reason':str(exc)})
            finally:page.close()
    if not matches and press_release: raise ValueError('Press release with summary Ind AS table; full consolidated interim filing required')
    if len(matches)!=1 or failures:raise ValueError(f'Expected one supported table; matches={len(matches)}, rejected={failures}')
    return matches[0]

def make_candidates(slot,path,sha,page,table):
    result=[]
    for metric,row in table['rows'].items():
        for i,col in enumerate(table['columns']):
            flags=['period_and_numeric_alignment_pending_visual_validation']
            if table['rejected_rows']: flags.append('table_has_rejected_rows')
            explicit=table['header_evidence']['unit_evidence']=='explicit_text'
            if not explicit:flags.append('currency_glyph_missing_visual_review')
            if any(c['status']=='review' and c['column']==i+1 for c in table['arithmetic_checks']):flags.append('arithmetic_mismatch_review')
            r={'ticker':'TCS','slot_id':slot,'source_sha256':sha,'source_path':str(path),'pdf_page':page,'row_bbox_pt_top_origin':row['bbox_pt'],'column_index':i+1,'raw_line':row['raw_line'],'raw_token':row['tokens'][i],'raw_label':row['raw_label'],'basis':'consolidated','metric':metric,'value':row['values'][i],'unit':'INR crore' if explicit else None,'unit_candidate':'INR crore','operations_scope':'as_reported_unspecified',**col,'header_evidence':table['header_evidence'],'flags':flags,'status':'candidate_pending_review','approved_for_ingestion':False}
            r['candidate_id']=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest();result.append(r)
    return result

def main():
    from audit_corpus_inventory import load_manifest,expected_path
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--local-use-confirmed',action='store_true');a=ap.parse_args()
    if not a.local_use_confirmed:ap.error('Confirm applicable source terms permit local processing')
    root=a.root.resolve();rows=load_manifest(root/'data/corpus_manifest_p0_v1.csv');raw=json.loads((root/'data/processed/extraction/corpus_raw_v1/manifest_all.json').read_text());manifest={r['slot_id']:r for r in raw if r['format']=='pdf'}
    out=root/'data/processed/extraction/tcs_income_v2';out.mkdir(parents=True,exist_ok=True);results=[];facts=[]
    for row in rows:
        if row['Ticker']!='TCS' or row['Period']=='FY':continue
        slot=row['Slot ID'];path=expected_path(root,row)
        try:
            entry=manifest[slot];sha=digest(path)
            if entry['status']!='extracted_pending_review' or entry['path']!=str(path.relative_to(root)) or entry['sha256']!=sha:raise ValueError('Source hash/path/status mismatch')
            page,table=map_document(path,row['FY'],int(row['Period'][1:]))
            if digest(path)!=sha:raise ValueError('Source changed during mapping')
            records=make_candidates(slot,path.relative_to(root),sha,page,table);facts.extend(records)
            rec={'slot_id':slot,'source_sha256':sha,'pdf_page':page,'status':'candidate_extracted','candidate_count':len(records),'table':table}
        except Exception as exc:rec={'slot_id':slot,'status':'quarantined','reason':str(exc)}
        results.append(rec);print(slot,rec['status'],rec.get('candidate_count',0),rec.get('reason',''),flush=True)
    summary={'version':VERSION,'documents':len(results),'status':dict(Counter(r['status'] for r in results)),'candidate_facts':len(facts),'by_metric':dict(Counter(f['metric'] for f in facts)),'unit_evidence':dict(Counter(f['header_evidence']['unit_evidence'] for f in facts)),'arithmetic_checks':dict(Counter(c['status'] for r in results for c in r.get('table',{}).get('arithmetic_checks',[]))),'verified_facts':0,'identity_verified':0,'cloud_ingestion_allowed':False,'network_calls':0}
    for name,obj in [('candidate_facts.json',facts),('table_review.json',results),('summary.json',summary)]:
        dest=out/name;tmp=dest.with_suffix('.part');tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n');tmp.replace(dest)
    print(json.dumps(summary,indent=2));print('Output:',out.relative_to(root))
if __name__=='__main__':main()
