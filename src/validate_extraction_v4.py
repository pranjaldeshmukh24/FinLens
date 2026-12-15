"""Reproduce the curated V4 extraction benchmark; never upload or approve for production."""
import json, hashlib, re
from pathlib import Path
from decimal import Decimal, InvalidOperation
from collections import Counter
ROOT = Path(__file__).resolve().parents[1]

def value(v):
    if v is None: return None
    s = str(v).replace(',', '').strip()
    if s.startswith('(') and s.endswith(')'): s = '-' + s[1:-1]
    try: return Decimal(s)
    except InvalidOperation: return None

def label(s):
    return re.sub(r'\s+', '', s).casefold()

def main():
    cases = json.loads((ROOT/'datasets/private/v4_reference_rows.json').read_text())
    results=[]; facts=[]; counts=Counter(); docs={}
    for c in cases:
        slot=c['slot_id']
        if slot not in docs:
            fs=list((ROOT/'data/processed/extraction/layout_v4'/slot).glob('*_layout_v4.json'))
            if len(fs)!=1: raise SystemExit(f'Expected exactly one V4 output for {slot}; found {len(fs)}')
            d=json.loads(fs[0].read_text()); m=d['document']
            pdfs=list((ROOT/'data/raw').rglob(slot+'.pdf'))
            if len(pdfs)!=1: raise SystemExit(f'Expected exactly one local PDF for {slot}')
            digest=hashlib.sha256(pdfs[0].read_bytes()).hexdigest()
            if not (digest==c['sha256']==m['sha256'] and m['slot_id']==slot and m['extractor_version']=='configurable-layout-v4'):
                raise SystemExit(f'Source/version mismatch: {slot}')
            docs[slot]=d
        d=docs[slot]; p=next(x for x in d['pages'] if x['pdf_page']==c['pdf_page'])
        r=p['rows'][c['row_index_zero_based']]
        if r['label_raw']!=c['expected_candidate_label'] or r['values_raw']!=c['expected_candidate_raw']:
            raise SystemExit(f'Candidate changed; re-audit row locator: {c["case_id"]}')
        ref=[value(v) for v in c['reference_values']]; got=[value(v) for v in r['values_candidate']]
        cell_hits=sum(a is not None and a==b for a,b in zip(ref,got))
        numeric_ok=len(ref)==len(got) and cell_hits==len(ref)
        context_ok=p['column_periods']==c['periods'] and p['reporting_basis']=='consolidated' and p['currency']=='INR' and p['default_unit'].startswith('crore')
        label_ok=label(r['label_raw'])==label(c['source_label'])
        passed=numeric_ok and context_ok and label_ok and not c['known_duplicate']
        counts['rows']+=1; counts['cells']+=len(ref); counts['cell_matches']+=cell_hits; counts['passed']+=passed
        counts['flagged']+=bool(r['flags']); counts['flagged_pass']+=bool(r['flags']) and passed
        results.append({'case_id':c['case_id'],'slot_id':slot,'pdf_page':c['pdf_page'],'label':c['source_label'],'expected_values':c['reference_values'],'candidate_values':r['values_candidate'],'label_match':label_ok,'context_match':context_ok,'known_duplicate':c['known_duplicate'],'numeric_matches':cell_hits,'numeric_total':len(ref),'flags':r['flags'],'row_pass':passed})
        if passed:
            for period,v in zip(c['periods'],ref):
                facts.append({'slot_id':slot,'ticker':slot.split('-')[0],'metric':c['metric'],'period':period,'value':format(v,'f'),'currency':'INR','unit':'crore','reporting_basis':'consolidated','source_url':c['source_url'],'pdf_page':c['pdf_page'],'sha256':c['sha256'],'source_locator':r['source_locator'],'quality_status':'sample_verified_local','rights_status':'pending_review','cloud_ingestion_allowed':False,'benchmark_case_id':c['case_id']})
    out=ROOT/'data/processed/validation/v4'; out.mkdir(parents=True,exist_ok=True)
    (out/'benchmark_results.json').write_text(json.dumps({'summary':dict(counts),'cases':results},indent=2)+'\n')
    (out/'local_verified_facts.json').write_text(json.dumps(facts,indent=2)+'\n')
    for slot in docs:
        rs=[x for x in results if x['slot_id']==slot]; print(f'{slot}: {sum(x["row_pass"] for x in rs)}/{len(rs)} rows passed')
    print(f'Exact row matches: {counts["passed"]}/{counts["rows"]}')
    print(f'Numeric cells matched (manually located rows): {counts["cell_matches"]}/{counts["cells"]}')
    print(f'Flagged sampled rows passing: {counts["flagged_pass"]}/{counts["flagged"]}')
    print(f'Local sample-verified facts: {len(facts)}')
    print('Rights pending; no database writes. Maruti excluded from numerical benchmark.')
    print('Output:',out)
if __name__=='__main__': main()
