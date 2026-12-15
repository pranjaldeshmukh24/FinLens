"""Checksum-bound assisted Maruti current-quarter mapping; not independent verification."""
import argparse, hashlib, json, re
from collections import Counter
from decimal import Decimal
from pathlib import Path
import pdfplumber
ROOT = Path(__file__).resolve().parents[1]
ROWS = {
 'I': ('revenue_from_operations','Total Revenue from operations'),
 'II': ('other_income','Other income'),
 'III': ('total_income','Total Income (I+II)'),
 'IV': ('total_expenses','Total Expenses'),
 'V': ('share_of_profit_associates','Share of profit of associates'),
 'VI': ('share_of_profit_joint_ventures','Share of profit of joint ventures'),
 'VII': ('profit_before_tax','Profit before tax (III-IV+V+VI)'),
 'VIII': ('total_tax_expense','Total tax expense'),
 'IX': ('profit_for_period','Profit for the period (VII-VIII)')}

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def number(token):
    if not isinstance(token,str): raise ValueError('numeric token must be string')
    if not re.fullmatch(r'(?:\d+|\d{1,3}(?:,\d{3})+|\((?:\d+|\d{1,3}(?:,\d{3})+)\))',token): raise ValueError('ambiguous numeric token')
    return Decimal(token.replace(',','').replace('(','-').replace(')',''))
def to_crore(value, unit):
    if unit!='INR million': raise ValueError('unsupported source unit')
    return value/Decimal(10)
def period(slot):
    m=re.fullmatch(r'MARUTI-(20\d\d)-(\d\d)-Q([1-4])-QR',slot)
    if not m or int(m[2])!=(int(m[1])+1)%100: raise ValueError('invalid slot')
    y,q=int(m[1]),int(m[3]);return f'{y+int(q==4)}-{["06-30","09-30","12-31","03-31"][q-1]}'
def checks(v):
    rules=[('revenue_plus_other','III',('I','II'),()),('income_less_expenses_plus_equity_profit','VII',('III','V','VI'),('IV',)),('pbt_less_tax','IX',('VII',),('VIII',))]
    result=[]
    for name,target,plus,minus in rules:
        if not all(x in v for x in (target,*plus,*minus)):continue
        diff=v[target]-sum((v[x] for x in plus),Decimal(0))+sum((v[x] for x in minus),Decimal(0))
        result.append(dict(check=name,difference_inr_crore=str(diff),status='exact' if diff==0 else 'mismatch'))
    return result

def native_token(text,row,count):
    # Only complete, strictly formatted rows with exact labels are eligible.
    label=ROWS[row][1]; prefix=rf'^\s*{row}\s+{re.escape(label)}\s+'
    lines=[line.strip() for line in text.splitlines() if re.match(prefix,line,re.I)]
    if len(lines)!=1:return None,None
    line=lines[0]; tokens=re.sub(prefix,'',line,flags=re.I).split()
    if len(tokens)!=count:return None,line
    try: [number(t) for t in tokens]
    except ValueError:return None,line
    return tokens[0],line

def map_doc(path,ref):
    base=dict(slot_id=ref['slot_id'],pdf_page=ref['pdf_page']);slot=ref['slot_id']
    if not path.is_file():return [],dict(base,status='quarantined',reason='missing source')
    digest=sha(path)
    if digest!=ref['source_sha256']:return [],dict(base,status='quarantined',reason='source hash mismatch',source_sha256=digest)
    if period(slot)!=ref['period_end'] or ref['basis']!='consolidated' or ref['duration_months']!=3 or ref['source_unit']!='INR million' or set(ref['values'])!=set(ROWS):
        return [],dict(base,status='quarantined',reason='invalid reference metadata')
    with pdfplumber.open(path) as pdf:
        if not 1<=ref['pdf_page']<=len(pdf.pages):return [],dict(base,status='quarantined',reason='invalid page')
        text=pdf.pages[ref['pdf_page']-1].extract_text() or ''
    facts=[]; conflicts=[];v={};routes=Counter()
    for row,(metric,label) in ROWS.items():
        raw=ref['values'][row]; visual=number(raw); token,line=native_token(text,row,ref['column_count'])
        if token is not None and number(token)!=visual:
            conflicts.append(dict(row=row,metric=metric,native_token=token,visual_token=raw));continue
        route='native_visual_agreement' if token is not None else 'visual_transcription_fallback';routes[route]+=1
        val=to_crore(visual,ref['source_unit']);v[row]=val
        facts.append(dict(base,source_sha256=digest,ticker='MARUTI',basis='consolidated',metric=metric,source_row_number=row,source_column_number=1,period_end=ref['period_end'],fy='-'.join(slot.split('-')[1:3]),period=slot.split('-')[3],duration_months=3,period_kind='duration',raw_value=raw,source_unit=ref['source_unit'],unit='INR crore',value=str(val),source_label=label,source_header=ref['header'],source_header_note=ref.get('header_note',''),unit_evidence='visual_header_review',native_token=token,native_line=line,extraction_route=route,status='candidate_pending_validation',comparability_note='Current-quarter as originally reported; later comparative changes require reconciliation; see filing notes.'))
    audit=checks(v)
    return facts,dict(base,source_sha256=digest,status='candidate_extracted' if len(facts)==len(ROWS) else 'partial_pending_review' if facts else 'quarantined',candidate_count=len(facts),routes=dict(routes),conflicts=conflicts,arithmetic_checks=audit,header=ref['header'],source_unit=ref['source_unit'],native_text_available=bool(text.strip()))

def run(root,refs_path,output):
    refs=json.loads(refs_path.read_text())['documents'];expected={f'MARUTI-{y}-{(y+1)%100:02d}-Q{q}-QR' for y in range(2023,2026) for q in range(1,5)}
    if len(refs)!=12 or {r['slot_id'] for r in refs}!=expected:raise ValueError('reference slot coverage mismatch')
    facts=[]; reviews=[]
    for ref in refs:
        slot=ref['slot_id'];p=root/'data/raw/MARUTI'/'-'.join(slot.split('-')[1:3])/'quarterly_results'/(slot+'.pdf')
        try:rows,review=map_doc(p,ref)
        except Exception as e:rows,review=[],dict(slot_id=slot,status='quarantined',reason=str(e))
        facts.extend(rows);reviews.append(review);print(slot,review['status'],len(rows),review.get('routes',{}))
    summary=dict(version='maruti-income-mapping-v1',documents=len(refs),status=dict(Counter(r['status'] for r in reviews)),candidate_facts=len(facts),by_route=dict(Counter(f['extraction_route'] for f in facts)),by_source_unit=dict(Counter(f['source_unit'] for f in facts)),arithmetic_checks=dict(Counter(c['status'] for r in reviews for c in r.get('arithmetic_checks',[]))),native_visual_conflicts=sum(len(r.get('conflicts',[])) for r in reviews),native_text_available_documents=sum(bool(r.get('native_text_available')) for r in reviews),verified_facts=0,identity_verified=0,cloud_ingestion_allowed=False,network_calls=0)
    output.mkdir(parents=True,exist_ok=True)
    for name,obj in [('candidate_facts.json',facts),('table_review.json',reviews),('summary.json',summary)]: (output/name).write_text(json.dumps(obj,indent=2)+'\n')
    print(json.dumps(summary,indent=2));return summary

def main():
    p=argparse.ArgumentParser();p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm permitted local processing before proceeding')
    run(ROOT,ROOT/'datasets/private/maruti_visual_candidates_v1.json',ROOT/'data/processed/extraction/maruti_income_v1')
if __name__=='__main__':main()
