"""Local PDF recovery pilot; preserve native alternatives and OCR candidates, never approve facts."""
import argparse
import csv
import io
import json
import re
import shutil
import subprocess
import tempfile
import time
from collections import Counter, defaultdict
from importlib.metadata import version
from pathlib import Path

from audit_corpus_inventory import ROOT, load_manifest, expected_path
from extract_corpus_raw import digest, emit, route_page

VERSION = 'pdf-recovery-pilot-v1'
LOW_SLOTS = ('HDFCBANK-2023-24-Q3-QR', 'HDFCBANK-2024-25-Q2-QR',
             'HDFCBANK-2025-26-Q4-QR', 'MARUTI-2023-24-Q1-QR',
             'MARUTI-2024-25-Q2-QR', 'MARUTI-2025-26-Q1-QR')
ENC_SLOT = 'TCS-2024-25-FY-AR'


def select_pilot(routes):
    """Six midpoint low-text pages from distinct filings, six spread encoding pages."""
    chosen=[]
    for slot in LOW_SLOTS:
        pages=sorted(n for n, r in routes.get(slot, {}).items() if r=='low_text_review')
        if pages: chosen.append((slot,pages[len(pages)//2],'low_text_review'))
    pages=sorted(n for n,r in routes.get(ENC_SLOT, {}).items() if r=='encoding_review')
    n=min(6,len(pages))
    for i in range(n):
        idx=(i*(len(pages)-1))//max(n-1,1)
        chosen.append((ENC_SLOT,pages[idx],'encoding_review'))
    return chosen


def text_screen(text):
    # These are heuristics, not correctness or recall measures.
    return {'nonspace_characters':len(re.sub(r'\s','',text)),
            'replacement_characters':text.count('\ufffd'),
            'cid_markers':len(re.findall(r'\(cid:\d+\)',text)),
            'private_use_characters':sum(0xE000<=ord(c)<=0xF8FF for c in text),
            'flags':route_page(text)}


def usable_screen(screen):
    return (screen['nonspace_characters']>=40 and not screen['replacement_characters']
            and not screen['cid_markers'] and not screen['private_use_characters'])


def parse_tsv(tsv):
    words=[]
    for row in csv.DictReader(io.StringIO(tsv), delimiter='\t'):
        if row.get('level')!='5' or not (row.get('text') or '').strip(): continue
        x,y,w,h=(int(row[k]) for k in ('left','top','width','height'))
        if min(x,y,w,h)<0 or w==0 or h==0: raise ValueError('Invalid OCR word box')
        confidence=float(row['conf'])
        if not 0<=confidence<=100: raise ValueError('Invalid OCR confidence')
        words.append({'text':row['text'],'bbox_px':[x,y,x+w,y+h],
                      'confidence':confidence,'block':int(row['block_num']),
                      'paragraph':int(row['par_num']),'line':int(row['line_num']),
                      'word':int(row['word_num'])})
    return words


def read_bound(root, rows):
    """Verify geometry outputs before selecting recovery pages."""
    out=root/'data/processed/extraction/pdf_rows_v1'; entries={}; routes={}
    for scope in ('quarterly','annual'):
        data=json.loads((out/f'manifest_{scope}.json').read_text())
        for entry in data:
            slot=entry['slot_id']
            if slot in entries or slot not in rows or entry['status']!='processed_pending_review':
                raise ValueError(f'Unexpected geometry entry: {slot}')
            if (rows[slot]['Period']=='FY')!=(scope=='annual'): raise ValueError('Scope mismatch')
            p=(root/entry['output']).resolve()
            if p.parent!=out.resolve() or digest(p)!=entry['output_sha256']:
                raise ValueError(f'Geometry output changed: {slot}')
            with p.open(encoding='utf-8') as f:
                h=json.loads(next(f))
                if h.get('kind')!='source' or h.get('slot_id')!=slot or h.get('source_sha256')!=entry['source_sha256']:
                    raise ValueError(f'Geometry header mismatch: {slot}')
                r={}
                for line in f:
                    page=json.loads(line); num=page['pdf_page']
                    if num in r or page.get('kind')!='pdf_page_rows': raise ValueError(f'Invalid geometry page: {slot}/{num}')
                    r[num]=page['route']
            if sorted(r)!=list(range(1,entry['counts']['pages']+1)): raise ValueError(f'Incomplete pages: {slot}')
            routes[slot]=r; entries[slot]=entry
    if set(entries)!=set(rows): raise ValueError('Both complete geometry manifests required')
    return entries,routes


def ocr_page(page, exe, dpi=300):
    bitmap=page.render(scale=dpi/72)
    try:
        with tempfile.TemporaryDirectory(prefix='finlens_ocr_') as tmp:
            img=bitmap.to_pil(); width,height=img.size
            path=Path(tmp)/'page.png'; img.save(path); img.close()
            result=subprocess.run([exe,str(path),'stdout','-l','eng','--psm','3','tsv'],
                                  capture_output=True,text=True,encoding='utf-8',timeout=120,check=True)
            words=parse_tsv(result.stdout)
            if any(w['bbox_px'][2]>width or w['bbox_px'][3]>height for w in words):
                raise ValueError('OCR word box exceeds image dimensions')
            lines=defaultdict(list)
            for w in words: lines[(w['block'],w['paragraph'],w['line'])].append(w['text'])
            return {'engine':'tesseract','dpi':dpi,'psm':3,'image_width_px':width,'image_height_px':height,
                    'coordinate_system':'rendered_image_pixels_top_left','words':words,
                    'text':'\n'.join(' '.join(t) for t in lines.values()),
                    'word_count':len(words),'low_confidence_words':sum(w['confidence']<80 for w in words),
                    'status':'pending_visual_validation'}
    finally: bitmap.close()


def recover_page(page, route, exe=None):
    start=time.perf_counter(); textpage=page.get_textpage()
    try: text=textpage.get_text_bounded()
    finally: textpage.close()
    screen=text_screen(text); native={'engine':'pdfium','text':text,'screen':screen,
            'screen_pass':usable_screen(screen),'seconds':round(time.perf_counter()-start,4)}
    # Do not OCR an encoding page if an alternative text layer passes a basic screen.
    needs_ocr=not native['screen_pass']
    record={'route':route,'native':native,'ocr_needed':needs_ocr,'ocr':None,
            'status':'pending_visual_validation','verified_facts':0}
    if needs_ocr and exe:
        start=time.perf_counter()
        try:
            result=ocr_page(page,exe); result['screen']=text_screen(result['text']); result['seconds']=round(time.perf_counter()-start,4)
            record['ocr']=result
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            record['ocr_error']=str(exc)
    return record


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--ocr',action='store_true',help='Use local Tesseract for pages failing the native text screen')
    parser.add_argument('--local-use-confirmed',action='store_true')
    args=parser.parse_args()
    if not args.local_use_confirmed: parser.error('Confirm applicable terms permit local processing')
    exe=shutil.which('tesseract') if args.ocr else None
    if args.ocr and not exe: parser.error('Tesseract not found; install it before running --ocr')
    import pypdfium2 as pdfium
    root=args.root.resolve(); rows={r['Slot ID']:r for r in load_manifest(root/'data/corpus_manifest_p0_v1.csv')}
    entries,routes=read_bound(root,rows); selection=select_pilot(routes)
    if len(selection)!=12: parser.error(f'Expected 12 pilot pages; found {len(selection)}; inspect source routes')
    out=root/'data/processed/extraction/pdf_recovery_pilot_v1';out.mkdir(parents=True,exist_ok=True)
    tag='with_ocr' if args.ocr else 'native_only'; records=[]; counts=Counter()
    for slot in dict.fromkeys(s for s,_,_ in selection):
        source=expected_path(root,rows[slot]); entry=entries[slot]
        if digest(source)!=entry['source_sha256']: raise ValueError(f'Source checksum changed: {slot}')
        doc=pdfium.PdfDocument(source)
        try:
            if len(doc)!=entry['counts']['pages']: raise ValueError(f'Page count changed: {slot}')
            for _,number,route in (s for s in selection if s[0]==slot):
                page=doc[number-1]
                try:
                    r=recover_page(page,route,exe)
                    r.update(slot_id=slot,pdf_page=number,source_sha256=entry['source_sha256'],geometry_sha256=entry['output_sha256'])
                    records.append(r);counts['pages']+=1;counts[route]+=1
                    counts['native_screen_pass' if r['native']['screen_pass'] else 'native_screen_fail']+=1
                    if r['ocr_needed']: counts['ocr_needed']+=1
                    if r['ocr'] is not None:
                        counts['ocr_completed']+=1;counts['ocr_words']+=r['ocr']['word_count'];counts['ocr_low_confidence_words']+=r['ocr']['low_confidence_words']
                    if r.get('ocr_error'): counts['ocr_errors']+=1
                    print(slot,number,route,'native screen:',r['native']['screen_pass'],'OCR words:',r['ocr']['word_count'] if r['ocr'] else None,flush=True)
                finally: page.close()
        finally: doc.close()
        if digest(source)!=entry['source_sha256']: raise ValueError(f'Source changed during recovery: {slot}')
    target=out/f'{tag}.jsonl'; tmp=target.with_suffix('.part')
    with tmp.open('w',encoding='utf-8') as stream:
        for r in records: emit(stream,r)
    tmp.replace(target)
    summary={'version':VERSION,'mode':tag,'pdfium_version':version('pypdfium2'),
             'tesseract_version':subprocess.run([exe,'--version'],capture_output=True,text=True,timeout=10,check=True).stdout.splitlines()[0] if exe else None,
             'counts':dict(counts),'selection':[{'slot_id':s,'pdf_page':n,'route':r} for s,n,r in selection],
             'output_sha256':digest(target),'verified_facts':0,'cloud_ingestion_allowed':False,'network_calls':0}
    (out/f'summary_{tag}.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2)); print('Output:',out.relative_to(root))

if __name__=='__main__': main()
