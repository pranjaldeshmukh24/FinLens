"""Development benchmark of manual cell crops vs saved whole-page OCR. No fact approval."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import time
from collections import Counter
from pathlib import Path

from audit_corpus_inventory import ROOT, load_manifest, expected_path
from extract_corpus_raw import digest
from recover_pdf_pilot import parse_tsv

VERSION = 'ocr-cell-benchmark-v1'
PILOT_SHA = '730339509efe08c83419955a2c8d1c67eee68d2ca377c6bdc8eb32e2c1852c48'
# Manually visually read from the exact PDF pages. Coordinates refer to a reference raster,
# then are scaled to the current rendered size. Development anchors, not held-out labels.
CONFIGS = [
    dict(slot_id='MARUTI-2023-24-Q1-QR', pdf_page=3,
         source_sha256='65fab466de86fbeb1f3bb0315535954d4bc078b489a3505e8d35e4619d8e637d',
         reference_size=(1012,1431), basis='consolidated',
         periods=['2023-06-30','2023-03-31','2022-06-30','2023-03-31 FY'],
         x=[574,678,790,891,992], y=[(339,356),(370,385)],
         expected=[[323385,320596,265117,1175713],[333169,328025,265927,1197120]]),
    dict(slot_id='MARUTI-2025-26-Q1-QR', pdf_page=3,
         source_sha256='94f373711f75d3fe0067354224a1ccc49bdcb7a4ac2e973c98e9dceb995bc555',
         reference_size=(1041,1347), basis='standalone',
         periods=['2025-06-30','2025-03-31','2024-06-30','2025-03-31 FY'],
         x=[507,615,723,832,945], y=[(371,389),(406,423)],
         expected=[[384136,406738,355314,1519001],[402366,421204,365065,1566505]])
]
METRICS = ['total_revenue_from_operations','total_income']


def anchors(cfg):
    for i, (y0,y1) in enumerate(cfg['y']):
        for j,(x0,x1) in enumerate(zip(cfg['x'],cfg['x'][1:])):
            yield dict(id=f'{cfg["slot_id"]}:{i+1}:{j+1}',metric=METRICS[i],period=cfg['periods'][j],
                       unit='INR million',basis=cfg['basis'],expected=cfg['expected'][i][j],
                       reference_bbox=[x0,y0,x1,y1])


def scaled_box(box, reference, size):
    return [round(v*size[i%2]/reference[i%2]) for i,v in enumerate(box)]


def in_box(words, box):
    x0,y0,x1,y1=box
    return sorted([w for w in words if x0 <= (w['bbox_px'][0]+w['bbox_px'][2])/2 < x1
                  and y0 <= (w['bbox_px'][1]+w['bbox_px'][3])/2 < y1],key=lambda w:w['bbox_px'][0])


def evaluate(words, expected):
    # Ignore isolated vertical table borders only. Never repair punctuation or digits.
    raw=[w['text'] for w in words if w['text'].strip() not in ('|','¦')]
    result={'tokens':raw,'value':None,'status':'missing'}
    if not raw: return result
    if len(raw)!=1 or not re.fullmatch(r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)',raw[0]):
        result['status']='malformed';return result
    result['value']=int(raw[0].replace(',',''))
    result['status']='exact_match' if result['value']==expected else 'wrong_value'
    return result


def make_montage(img, cfg, records):
    from PIL import Image,ImageOps
    # Keep 300 dpi source render. Inset from vertical borders; preserve source digits.
    # This is an oracle/manual-layout experiment, not automatic table detection.
    crops=[]
    for rec in records:
        x0,y0,x1,y1=rec['reference_bbox']
        box=scaled_box([x0+2,y0,x1-2,y1],cfg['reference_size'],img.size)
        crop=ImageOps.autocontrast(img.crop(tuple(box)).convert('L'))
        crops.append(crop)
    width=max(c.width for c in crops)+80
    band=max(c.height for c in crops)+60
    canvas=Image.new('L',(width,band*len(crops)),255)
    boxes=[]
    for i,crop in enumerate(crops):
        canvas.paste(crop,(40,i*band+30))
        boxes.append([0,i*band,width,(i+1)*band])
    return canvas,boxes


def verify_pilot(path, summary):
    if digest(path)!=PILOT_SHA or summary.get('output_sha256')!=PILOT_SHA:
        raise ValueError('Pilot JSONL does not match the reviewed benchmark; do not silently reuse anchors.')
    items=[json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    keys=[(r['slot_id'],r['pdf_page']) for r in items]
    if len(items)!=12 or len(set(keys))!=12: raise ValueError('Incomplete or duplicate pilot records')
    return dict(zip(keys,items))


def summarize(records,key):
    counts=Counter(r[key]['status'] for r in records if key in r)
    total=sum(counts.values())
    return {'cells':total,'statuses':dict(counts),'exact_match_rate':counts['exact_match']/total if total else None}


def run(root, use_ocr):
    import pypdfium2 as pdfium
    p=root/'data/processed/extraction/pdf_recovery_pilot_v1'
    pilot=verify_pilot(p/'with_ocr.jsonl',json.loads((p/'summary_with_ocr.json').read_text()))
    rows={r['Slot ID']:r for r in load_manifest(root/'data/corpus_manifest_p0_v1.csv')}
    exe=shutil.which('tesseract') if use_ocr else None
    if use_ocr and not exe: raise ValueError('Tesseract missing')
    out=root/'data/processed/extraction/ocr_cell_benchmark_v1';out.mkdir(parents=True,exist_ok=True)
    results=[];page_runs=[]
    for cfg in CONFIGS:
        key=(cfg['slot_id'],cfg['pdf_page']);saved=pilot[key];ocr=saved['ocr']
        src=expected_path(root,rows[key[0]])
        if digest(src)!=cfg['source_sha256'] or saved['source_sha256']!=cfg['source_sha256']:
            raise ValueError(f'Source hash changed: {key[0]}')
        recs=list(anchors(cfg));size=(ocr['image_width_px'],ocr['image_height_px'])
        for r in recs:
            box=scaled_box(r['reference_bbox'],cfg['reference_size'],size)
            r['whole_page']=evaluate(in_box(ocr['words'],box),r['expected'])
        pr={'slot_id':key[0],'pdf_page':key[1],'source_sha256':cfg['source_sha256'],'whole_page_seconds':ocr['seconds']}
        if use_ocr:
            start=time.perf_counter();doc=pdfium.PdfDocument(src)
            try:
                page=doc[key[1]-1];bitmap=page.render(scale=300/72)
                try:
                    img=bitmap.to_pil();canvas,boxes=make_montage(img,cfg,recs)
                    try:
                        with tempfile.TemporaryDirectory(prefix='finlens_cells_') as tmp:
                            image=Path(tmp)/'cells.png';canvas.save(image)
                            proc=subprocess.run([exe,str(image),'stdout','-l','eng','--psm','6','tsv'],capture_output=True,text=True,encoding='utf-8',timeout=120,check=True)
                            words=parse_tsv(proc.stdout)
                        for r,box in zip(recs,boxes): r['cropped_cells']=evaluate(in_box(words,box),r['expected'])
                    finally: canvas.close();img.close()
                finally: bitmap.close();page.close()
            finally: doc.close()
            pr['cropped_seconds']=round(time.perf_counter()-start,4)
        if digest(src)!=cfg['source_sha256']: raise ValueError('Source changed during benchmark')
        results.extend(recs);page_runs.append(pr)
        print(key[0],summarize(recs,'whole_page'),summarize(recs,'cropped_cells') if use_ocr else '',flush=True)
    report={'version':VERSION,'development_only':True,'manual_cell_regions':True,'pages':page_runs,'results':results,
            'whole_page':summarize(results,'whole_page'),'cropped_cells':summarize(results,'cropped_cells'),
            'verified_facts':0,'network_calls':0,'cloud_ingestion_allowed':False,'pilot_sha256':PILOT_SHA}
    dest=out/('with_crops.json' if use_ocr else 'baseline_only.json')
    tmp=dest.with_suffix('.part');tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(dest)
    print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2));print('Output:',dest.relative_to(root))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--local-use-confirmed',action='store_true');p.add_argument('--ocr',action='store_true');a=p.parse_args()
    if not a.local_use_confirmed:p.error('Confirm applicable terms permit local processing')
    run(a.root.resolve(),a.ocr)

if __name__=='__main__':main()
