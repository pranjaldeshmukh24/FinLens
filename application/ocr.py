"""Optional searchable text for image-only report pages. Needs Tesseract and PyMuPDF."""
import os,sys,subprocess,fitz,hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
def process(file):
 folder=Path(sys.argv[2]);folder.mkdir(exist_ok=True)
 doc=fitz.open(file)
 digest=hashlib.sha256(file.read_bytes()).hexdigest()
 count=0
 for page in doc:
  if len(page.get_text().strip())>=130:continue
  out=folder/(digest+'-'+str(page.number+1)+'.txt')
  if out.exists(): continue
  try:
   png=page.get_pixmap(dpi=150,colorspace=fitz.csGRAY).tobytes("png")
   res=subprocess.run(['tesseract','stdin','stdout','--psm','3'],input=png,capture_output=True,check=True,timeout=75,env=dict(os.environ,OMP_THREAD_LIMIT='1'))
   out.write_bytes(res.stdout);count+=1
  except Exception as e:print(file,page.number,e)
 return file.name,count
if __name__=='__main__':
 files=sorted(Path(sys.argv[1]).rglob('*.pdf'),key=lambda x:x.name)
 with ProcessPoolExecutor(max_workers=min(6,os.cpu_count() or 2)) as p:
  for v in p.map(process,[f for f in files if f.name.endswith(('-AR.pdf','-QR.pdf')) and 'superseded' not in f.parts and 'corrected' not in f.parts]):print(v,flush=True)
