"""Checksum-bound, current-quarter HDFC consolidated income statement mapping.
Visual transcriptions are candidates, not gold or independently verified facts.
No external inference, OCR repair, or database writes.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
ROWS = {1: ('interest_earned', 'interest earned'), 2: ('other_income', 'other income'),
        3: ('total_income', 'total income'), 4: ('interest_expended', 'interest expended'),
        5: ('operating_expenses', 'operating expenses'), 6: ('total_expenditure_excluding_provisions', 'total expenditure'),
        7: ('operating_profit_before_provisions', 'operating profit before provisions'),
        8: ('provisions_and_contingencies', 'provisions'), 10: ('profit_before_tax_ordinary_activities', 'profit from ordinary activities before tax'),
        11: ('tax_expense', 'tax expense'), 14: ('net_profit_before_minority_interest', 'net profit for the period before minority interest'),
        15: ('minority_interest', 'less: minority interest'), 16: ('net_profit_attributable_to_group', 'net profit for the period')}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def number(token, unit):
    # Strict source formatting, no decimal/comma substitution. Parentheses are negative.
    pattern = r'\d+' if unit == 'INR lakh' else r'\d+\.\d{2}' if unit == 'INR crore' else None
    if pattern is None:
        raise ValueError('unsupported unit')
    if re.fullmatch(pattern, token):
        return Decimal(token)
    if token.startswith('(') and token.endswith(')') and re.fullmatch(pattern, token[1:-1]):
        return -Decimal(token[1:-1])
    raise ValueError(f'ambiguous number: {token}')

def crore(value, unit):
    if unit == 'INR crore': return value
    if unit == 'INR lakh': return value / Decimal(100)
    raise ValueError('unsupported unit')

def period(slot):
    m = re.fullmatch(r'HDFCBANK-(20\d\d)-(\d\d)-Q([1-4])-QR', slot)
    if not m or int(m[2]) != (int(m[1])+1)%100: raise ValueError('invalid slot')
    y,q=int(m[1]),int(m[3]); return f'{y+int(q==4)}-{["06-30","09-30","12-31","03-31"][q-1]}'

def native_token(text, row, count):
    label = ROWS[row][1]
    lines = [line for line in text.splitlines() if re.match(r'^'+(r'(?:8|B)' if row==8 else str(row))+r'\s+'+re.escape(label)+r'\b', line.strip(), re.I)]
    if len(lines)!=1: return None, None
    line = lines[0].strip()
    # Numeric columns are the final N whitespace-delimited tokens on these reviewed layouts.
    # Strictly require numeric-looking suffix, not label fragments. Other columns can be malformed.
    toks=line.split()[-count:]
    if len(toks)!=count or not all(re.fullmatch(r'\(?[0-9][0-9,.]*\)?', t) for t in toks): return None,line
    return toks[0],line

def checks(values):
    rules=[('interest_plus_other',3,(1,2),()),('interest_plus_operating_expenses',6,(4,5),()),
           ('income_less_expenditure',7,(3,),(6,)),('operating_profit_less_provisions',10,(7,),(8,)),
           ('ordinary_pbt_less_tax',14,(10,),(11,)),('profit_less_minority',16,(14,),(15,))]
    result=[]
    for name,target,plus,minus in rules:
        if not all(x in values for x in (target,*plus,*minus)): continue
        diff=values[target]-(sum((values[x] for x in plus),Decimal(0))-sum((values[x] for x in minus),Decimal(0)))
        result.append({'check':name,'difference_inr_crore':str(diff),'status':'exact' if diff==0 else 'mismatch'})
    return result

def map_doc(path, ref):
    slot=ref['slot_id']; base={'slot_id':slot,'pdf_page':ref['pdf_page']}
    if not path.is_file(): return [],dict(base,status='quarantined',reason='missing source')
    digest=sha(path)
    if digest!=ref['source_sha256']: return [],dict(base,status='quarantined',reason='source hash mismatch',source_sha256=digest)
    if period(slot)!=ref['period_end'] or ref['basis']!='consolidated' or ref['duration_months']!=3:
        return [],dict(base,status='quarantined',reason='invalid reference metadata')
    with pdfplumber.open(path) as pdf:
        if not 1<=ref['pdf_page']<=len(pdf.pages): return [],dict(base,status='quarantined',reason='page outside PDF')
        text=pdf.pages[ref['pdf_page']-1].extract_text() or ''
    rows=[]; conflicts=[]; values={}; routes=Counter()
    for row,(metric,label) in ROWS.items():
        raw=ref['values'][str(row)]
        visual=number(raw,ref['source_unit'])
        token,line=native_token(text,row,ref['column_count']) if ref['native_text_expected'] else (None,None)
        native=None
        if token is not None:
            try: native=number(token,ref['source_unit'])
            except ValueError: pass
        if native is not None and native!=visual:
            conflicts.append({'row':row,'metric':metric,'native_token':token,'visual_token':raw}); continue
        route='native_visual_agreement' if native is not None else 'visual_transcription_fallback'
        routes[route]+=1; val=crore(visual,ref['source_unit']);values[row]=val
        rows.append(dict(base,source_sha256=digest,ticker='HDFCBANK',basis='consolidated',metric=metric,
                         source_row_number=row,source_column_number=1,period_end=ref['period_end'],fy=slot.split('-')[1]+'-'+slot.split('-')[2],period=slot.split('-')[3],duration_months=3,
                         period_kind='duration',raw_value=raw,source_unit=ref['source_unit'],unit='INR crore',value=str(val),
                         source_label=ref['labels'][str(row)],source_header=ref['header'],unit_evidence='visual_header_review',
                         native_token=token,native_line=line,extraction_route=route,status='candidate_pending_validation',
                         comparability_note='HDFC Ltd merger effective July 2023; pre/post merger comparison requires context'))
    audit=checks(values)
    # These rules omit extraordinary/exceptional items only because visual review confirms dash entries in both rows.
    if not ref['exceptional_and_extraordinary_dash']: audit=[c for c in audit if c['check'] not in ('operating_profit_less_provisions','ordinary_pbt_less_tax')]
    return rows,dict(base,source_sha256=digest,status='candidate_extracted' if rows else 'quarantined',candidate_count=len(rows),routes=dict(routes),conflicts=conflicts,arithmetic_checks=audit,header=ref['header'],source_unit=ref['source_unit'])

def run(root, refs_path, output):
    refs=json.loads(refs_path.read_text())['documents']; expected={f'HDFCBANK-{y}-{(y+1)%100:02d}-Q{q}-QR' for y in range(2023,2026) for q in range(1,5)}
    if len(refs)!=12 or {r['slot_id'] for r in refs}!=expected: raise ValueError('reference slot coverage mismatch')
    facts=[]; reviews=[]
    for ref in refs:
        slot=ref['slot_id']; fy='-'.join(slot.split('-')[1:3]);path=root/'data/raw/HDFCBANK'/fy/'quarterly_results'/(slot+'.pdf')
        try: rows,review=map_doc(path,ref)
        except Exception as exc: rows,review=[],{'slot_id':slot,'status':'quarantined','reason':str(exc)}
        facts.extend(rows); reviews.append(review)
        print(slot,review['status'],len(rows),review.get('routes',{}))
    summary={'version':'hdfc-income-mapping-v1','documents':len(refs),'status':dict(Counter(r['status'] for r in reviews)),
             'candidate_facts':len(facts),'by_route':dict(Counter(r['extraction_route'] for r in facts)),
             'by_source_unit':dict(Counter(r['source_unit'] for r in facts)), 'arithmetic_checks':dict(Counter(c['status'] for r in reviews for c in r.get('arithmetic_checks',[]))),
             'native_visual_conflicts':sum(len(r.get('conflicts',[])) for r in reviews),'verified_facts':0,'identity_verified':0,'cloud_ingestion_allowed':False,'network_calls':0}
    output.mkdir(parents=True,exist_ok=True)
    for name,obj in [('candidate_facts.json',facts),('table_review.json',reviews),('summary.json',summary)]: (output/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(summary,indent=2)); return summary

def main():
    p=argparse.ArgumentParser();p.add_argument('--local-use-confirmed',action='store_true'); a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm permitted local use before processing')
    run(ROOT,ROOT/'datasets/private/hdfc_visual_candidates_v1.json',ROOT/'data/processed/extraction/hdfc_income_v1')
if __name__=='__main__':main()
