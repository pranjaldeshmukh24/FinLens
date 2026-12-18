"""Read statement pages again at 320 dpi without relying on the text extraction layer.
Usage: python benchmark/recheck.py /path/to/FinLens/data/raw
Writes grayscale page renderings to the private app. Preserve these locally.
"""
from pathlib import Path
import fitz,hashlib,json,subprocess,sys,os
from concurrent.futures import ProcessPoolExecutor
root=Path(__file__).resolve().parents[1]
def one(args):
    p,slot,n,sha=args
    if hashlib.sha256(p.read_bytes()).hexdigest()!=sha: return slot,n,''
    with fitz.open(p) as doc:
        page=doc[n-1]
        im=page.get_pixmap(dpi=320,colorspace=fitz.csGRAY)
        page.get_pixmap(dpi=192,colorspace=fitz.csGRAY).pil_save(root/'web'/'statements'/f'{slot}-{n}.webp',format='WEBP',quality=84)
        text=subprocess.run(['tesseract','stdin','stdout','--psm','6'],input=im.tobytes('png'),capture_output=True,check=True,timeout=90,env=dict(os.environ,OMP_THREAD_LIMIT='1')).stdout.decode()
    return slot,n,text
if __name__=='__main__':
    folder=Path(sys.argv[1])
    (root/'web'/'statements').mkdir(exist_ok=True)
    needed={r['id'] for r in json.loads((root/'benchmark'/'audit.json').read_text())['details'] if r['state']=='manualCheck'}
    files={p.name:p for p in folder.rglob('*.pdf') if not p.is_symlink()}
    tasks=sorted({(files[r['slot']+'.pdf'],r['slot'],r['page'],r['sha256']) for r in json.loads((root/'data'/'financial.json').read_text()) if r['slot']+'.pdf' in files and r['page'] and (r['id'] in needed or r['ticker'] in ['HDFCBANK','MARUTI'] and 'Q' in r['period'])})
    with ProcessPoolExecutor(max_workers=5) as pool:
        text={s+'#'+str(n):t for s,n,t in pool.map(one,tasks) if t}
    (root/'benchmark'/'readback.json').write_text(json.dumps(text))
    print(len(text),'pages rendered and checked')
