"""Locate annual statement and narrative page candidates from existing local extracts."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path
from audit_corpus_inventory import ROOT, load_manifest
from extract_corpus_raw import digest
from extract_pdf_rows import bound_raw

VERSION = 'annual-page-discovery-v1'
STATEMENTS = {
    'income_statement': r'(?:statement of (?:profit and loss|profit or loss|income)|profit and loss (?:account|statement)|income statement)',
    'balance_sheet': r'(?:balance sheet|statement of financial position)',
    'cash_flow': r'(?:statement of cash flows?|cash flow statements?)',
    'changes_in_equity': r'(?:statement of changes in equity|changes in equity statement)',
}
NARRATIVE = {
    'management_discussion': r'management discussion (?:and|&) analysis',
    'risk_management': r'(?:risk management|principal risks|key risks|risk factors)',
    'business_overview': r'(?:business overview|business review|operating review|business performance)',
    'financial_notes': r'(?:notes to (?:the )?(?:consolidated |standalone )?financial statements|significant accounting policies|material accounting policies)',
    'segment_information': r'(?:segment information|segment reporting|operating segments)',
}
METRICS = {
    'income_statement': r'revenue from operations|interest earned|total income|profit (?:before|after) tax|profit for the (?:year|period)|total expenses',
    'balance_sheet': r'total assets|total liabilities|current assets|current liabilities|deposits|advances',
    'cash_flow': r'operating activities|investing activities|financing activities|cash and cash equivalents',
    'changes_in_equity': r'retained earnings|other equity|share capital|total equity|reserves',
}

def classify(text):
    lines = [' '.join(x.split()) for x in text.splitlines() if x.strip()]
    top = ' '.join(lines[:12]).lower()
    body = ' '.join(lines).lower()
    # Contents pages often have dotted leaders, or many headings and few data rows.
    toc = bool(re.search(r'\b(?:table of contents|contents|index to financial statements)\b', top)) or sum(bool(re.search(r'\.{3,}\s*\d+\s*$', l)) for l in lines)>=3
    numeric_rows = sum(len(re.findall(r'(?<!\w)[(\-]?\d[\d,]*(?:\.\d+)?\)?(?!\w)', l))>=2 for l in lines)
    results=[]
    for category,pattern in STATEMENTS.items():
        if not re.search(pattern,body): continue
        heading=bool(re.search(pattern,top)); metrics=len(set(re.findall(METRICS[category],body)))
        # Avoid inferring basis from arbitrary references within notes.
        con=bool(re.search(r'\bconsolidated\b',top)); stand=bool(re.search(r'\bstandalone\b',top))
        basis='consolidated_candidate' if con and not stand else 'standalone_candidate' if stand and not con else 'unknown_or_mixed'
        score=3*heading+min(metrics,4)+min(numeric_rows,5)+(2 if basis=='consolidated_candidate' else 0)-6*toc
        results.append({'category':category,'score':score,'heading_near_top':heading,'basis_hint':basis,'metric_signals':metrics,'numeric_row_signals':numeric_rows,'toc_hint':toc})
    for category,pattern in NARRATIVE.items():
        if re.search(pattern,top):
            results.append({'category':category,'score':3-6*toc,'heading_near_top':True,'basis_hint':'unknown_or_mixed','toc_hint':toc})
    return results

def recovery_pages(root, entry, raw_entry, directory, geometry_entry, page_count):
    if entry is None: return {}
    if (entry.get('version')!='pdf-recovery-corpus-v1' or entry.get('status')!='processed_pending_review' or entry.get('source_sha256')!=raw_entry['sha256'] or entry.get('geometry_sha256')!=geometry_entry['output_sha256']):
        raise ValueError('Recovery provenance mismatch')
    path=(root/entry['output']).resolve()
    if path.parent!=directory.resolve() or digest(path)!=entry['output_sha256']:
        raise ValueError('Recovery output checksum or location mismatch')
    with path.open(encoding='utf-8') as f:
        h=json.loads(next(f)); pages=[json.loads(line) for line in f]
    if any(h.get(k)!=entry.get(k) for k in ('version','slot_id','source_sha256','geometry_sha256','selection')) or h.get('kind')!='source':
        raise ValueError('Recovery header mismatch')
    expected={x['pdf_page']:x['route'] for x in entry['selection']}
    result={}
    for p in pages:
        n=p['pdf_page']
        if n in result or not 1<=n<=page_count or expected.get(n)!=p.get('route') or p.get('kind')!='recovered_page' or p.get('slot_id')!=entry['slot_id'] or p.get('source_sha256')!=entry['source_sha256'] or p.get('geometry_sha256')!=entry['geometry_sha256']:
            raise ValueError('Recovery page binding mismatch')
        result[n]=p
    if set(result)!=set(expected): raise ValueError('Incomplete recovery pages')
    return result

def discover(pages,recovery):
    hits=[]; flagged=[]
    for p in pages:
        n=p['pdf_page']; r=recovery.get(n,{})
        texts={'pdfplumber':p.get('text','')}
        native=r.get('native') or {}; ocr=r.get('ocr') or {}
        if native.get('screen_pass'): texts['pdfium']=native.get('text','')
        if ocr.get('text'): texts['ocr']=ocr['text']
        if p.get('kind')!='pdf_page' or set(p.get('flags',[])) & {'low_text_visual_review','possible_encoding_problem'}:
            flagged.append({'pdf_page':n,'raw_flags':p.get('flags',[]),'recovery_available':len(texts)>1})
        for method,text in texts.items():
            for hit in classify(text):
                hits.append({'pdf_page':n,'text_method':method,**hit})
    # Keep every signal in a local audit; choose only ranked review candidates for compact queue.
    queue={}
    for category in (*STATEMENTS,*NARRATIVE):
        best={}
        for hit in hits:
            if hit['category']!=category or hit['toc_hint'] or hit['score']<3: continue
            n=hit['pdf_page']; old=best.get(n)
            if old is None or hit['score']>old['score']: best[n]=hit
        queue[category]=sorted(best.values(),key=lambda x:(-x['score'],x['pdf_page']))[:8]
    return queue,hits,flagged

def index(entries):
    result={}
    for e in entries:
        if e['slot_id'] in result: raise ValueError('Duplicate manifest slot')
        result[e['slot_id']]=e
    return result

def run(root):
    rows=[r for r in load_manifest(root/'data/corpus_manifest_p0_v1.csv') if r['Period']=='FY']
    base=root/'data/processed/extraction'
    raw=index([e for e in json.loads((base/'corpus_raw_v1/manifest_all.json').read_text()) if e['format']=='pdf'])
    geo=index(json.loads((base/'pdf_rows_v1/manifest_annual.json').read_text()))
    recdir=base/'pdf_recovery_corpus_v1/with_ocr'
    rec=index(json.loads((recdir/'manifest.json').read_text()))
    if set(geo)!={r['Slot ID'] for r in rows}: raise ValueError('Incomplete annual geometry manifest')
    records=[]; all_hits=[]; errors=[]
    for row in rows:
        slot=row['Slot ID']
        try:
            path,pages=bound_raw(root,row,raw[slot]); g=geo[slot]
            if g.get('status')!='processed_pending_review' or g.get('source_sha256')!=raw[slot]['sha256'] or g.get('raw_sha256')!=raw[slot]['output_sha256'] or g['counts']['pages']!=len(pages): raise ValueError('Annual geometry provenance mismatch')
            gp=(root/g['output']).resolve()
            if gp.parent!=(base/'pdf_rows_v1').resolve() or digest(gp)!=g['output_sha256']: raise ValueError('Geometry output changed')
            recovery=recovery_pages(root,rec.get(slot),raw[slot],recdir,g,len(pages))
            required={p['pdf_page'] for p in pages if set(p.get('flags',[])) & {'low_text_visual_review','possible_encoding_problem'}}
            if not required<=set(recovery): raise ValueError('Missing flagged-page recovery; refresh annual recovery')
            queue,hits,flagged=discover(pages,recovery)
            records.append({'slot_id':slot,'source_path':str(path.relative_to(root)),'source_sha256':raw[slot]['sha256'],'raw_sha256':raw[slot]['output_sha256'],'pages':len(pages),'recovered_pages':len(recovery),'review_candidates':queue,'missing_candidate_categories':[k for k,v in queue.items() if not v],'flagged_pages':flagged,'approved_for_ingestion':False})
            all_hits.extend({'slot_id':slot,**h} for h in hits)
            print(slot,'screened',len(pages),'pages; candidate categories',sum(bool(v) for v in queue.values()),'/9',flush=True)
        except (OSError,ValueError,KeyError,TypeError) as exc:
            errors.append({'slot_id':slot,'error':str(exc)}); print(slot,'ERROR',exc,flush=True)
    counts={k:sum(bool(r['review_candidates'][k]) for r in records) for k in (*STATEMENTS,*NARRATIVE)}
    summary={'version':VERSION,'expected_documents':len(rows),'screened_documents':len(records),'pages_screened':sum(r['pages'] for r in records),'recovered_pages_consulted':sum(r['recovered_pages'] for r in records),'documents_with_candidate_by_category':counts,'candidate_signals':len(all_hits),'errors':errors,'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    out=base/'annual_discovery_v1';out.mkdir(parents=True,exist_ok=True)
    for name,obj in [('summary.json',summary),('review_queue.json',records),('all_signals.json',all_hits)]:
        tmp=out/(name+'.part');tmp.write_text(json.dumps(obj,indent=2)+'\n');tmp.replace(out/name)
    print(json.dumps(summary,indent=2));print('Output:',out.relative_to(root));return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable terms permit this local processing')
    if run(a.root.resolve())['errors']:raise SystemExit(1)

if __name__=='__main__':main()
