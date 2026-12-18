"""Build the report index, or extend it locally with matching originals.
python ingest.py --from-root ~/Projects/FinLens --merge
Never downloads, modifies, or adds original documents to the app.
"""
import argparse, gzip,hashlib,json,os,re,unicodedata
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parent/'data'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def clean(t):
 t=unicodedata.normalize("NFKC",t).replace('\xad','').replace('\x00','')
 t=re.sub(r"(?<=[a-z])-\n(?=[a-z])","",t)
 return re.sub(r'\s+',' ',t).strip()
def chunk(blocks):
 buf=''
 for b in blocks:
  b=clean(b)
  if not b:continue
  if len(buf)+len(b)>1080 and buf:yield buf;buf=''
  while len(b)>1250:
   end=max(b.rfind('. ',600,1160)+1,b.rfind(' ',820,1080))
   if end<600:end=1080
   yield b[:end].strip()
   b=b[end:].strip()
  buf=(buf+'\n'+b).strip()
 if buf:yield buf
def extract(args):
 import fitz
 item,files,ocr=args
 slot=item['slot'];chunks=[];pages=set();mode='selected';scans=[];empty=[];total=item.get('pages');unmatched=[]
 def read(file,idx=None):
  nonlocal total
  with fitz.open(file) as doc:
   if idx is None:total=len(doc)
   for page in doc:
    n=idx[page.number] if idx else page.number+1
    if n in pages:continue
    # Preserve original content-stream paragraph order on multi-column pages.
    blocks=[b[4] for b in page.get_text('blocks',flags=fitz.TEXTFLAGS_BLOCKS|fitz.TEXT_INHIBIT_SPACES) if b[6]==0]
    text=clean(' '.join(blocks));method='pdf'
    if len(text)<130 and ocr is not None:
     path=Path(ocr)/f"{item['sha256']}-{n}.txt"
     if path.exists() and len(clean(path.read_text()))>len(text):
      method='ocr';scans.append(n);blocks=path.read_text().split('\n\n');text=clean(' '.join(blocks))
    if len(text)<32:empty.append(n);continue
    pages.add(n)
    for t in chunk(blocks):
     if len(t)>18:chunks.append(dict(slot=slot,page=n,text=t,method=method))
 for f in files.get(slot+'.pdf',[]):
  if digest(f)!=item['sha256']:unmatched.append(f.name);continue
  read(f);mode='complete';break
 if not pages:
  for packet in item.get('packets',[]):
   for f in files.get(packet['file'],[]):
    if digest(f)==packet['sha']:
     read(f,packet['pages']);break
 if not pages:return slot,[],None
 return slot,chunks,dict(slot=slot,mode=mode,indexed=len(pages),pages=total,ocr=scans,blank=empty,chunkCount=len(chunks),rejected=unmatched)
def save(p,data):
 t=p.with_suffix(p.suffix+'.tmp');t.write_bytes(data);t.replace(p)
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--from-root',type=Path,required=True);ap.add_argument('--merge',action='store_true')
 ap.add_argument('--ocr-dir',type=Path);ap.add_argument('--output',type=Path,default=ROOT)
 ap.add_argument('--plain',action='store_true');args=ap.parse_args()
 src=args.from_root.expanduser();src=src/'data/raw' if (src/'data/raw').is_dir() else src
 if not src.is_dir():raise SystemExit('No input directory found')
 dest=args.output;dest.mkdir(parents=True,exist_ok=True);gz=dest/'chunks.json.gz';cov=dest/'coverage.json'
 catalog=json.loads((ROOT/'catalog.json').read_text())
 files={}
 for f in src.rglob('*.pdf'):
  if f.is_file() and not f.is_symlink():files.setdefault(f.name,[]).append(f)
 a={};c={}
 if args.merge:
  old=gzip.decompress(gz.read_bytes());metadata=json.loads(cov.read_text())
  assert hashlib.sha256(old).hexdigest()==metadata['sha256']
  for b in json.loads(old):a.setdefault(b['slot'],[]).append(b)
  c={v['slot']:v for v in metadata['reports']}
 jobs=[(item,files,args.ocr_dir) for item in catalog if item['slot'] not in c or (c[item['slot']]['mode']!='complete' and item['slot']+'.pdf' in files)]
 if not jobs:print('No new full reports found. Existing index preserved.');return
 with ProcessPoolExecutor(max_workers=min(5,os.cpu_count() or 2)) as pool:
  for s,rows,info in pool.map(extract,jobs):
   if info and (s not in c or info['mode']=='complete'):a[s]=rows;c[s]=info;print(s,info['mode'],info['indexed'],flush=True)
   elif not info:print('Missing or unmatched SHA-256:',s)
 if set(a)!={i['slot'] for i in catalog}:raise SystemExit('Index incomplete, kept previous files')
 l=[b for x in sorted(a) for b in a[x]];raw=json.dumps(l,separators=(',',':'),ensure_ascii=False).encode()
 out=dict(sha256=hashlib.sha256(raw).hexdigest(),chunks=len(l),reports=[c[s] for s in sorted(c)])
 print('Indexed',len(l),'chunks.',sum(i['indexed'] for i in c.values()),'pages.',sum(i['mode']=='complete' for i in c.values()),'full PDFs.',out['sha256'])
 if args.plain:save(dest/'chunks.json',raw)
 save(gz,gzip.compress(raw,compresslevel=6,mtime=0));save(cov,json.dumps(out,indent=2).encode())
if __name__=='__main__':main()
