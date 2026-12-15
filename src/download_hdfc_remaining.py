"""Local personal research acquisition only. No extraction/indexing/cloud permission implied."""
import argparse, csv, hashlib, json, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import requests
import pdfplumber

ROOT=Path(__file__).resolve().parents[1]
UA='FinLensPersonalResearch/1.0'
HOST='www.hdfc.bank.in'
MAX_BYTES=150*1024*1024

def permitted_url(url):
    p=urlparse(url)
    return p.scheme=='https' and p.netloc==HOST and p.path.startswith(('/content/dam/hdfcbankpws/in/en/', '/telugu/content/dam/hdfcbankpws/in/en/')) and p.path.lower().endswith('.pdf')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download',action='store_true')
    parser.add_argument('--personal-use-confirmed',action='store_true',help='Confirm you reviewed source terms and permitted local personal noncommercial use')
    a=parser.parse_args()
    rows=list(csv.DictReader((ROOT/'data/hdfc_acquisition_candidates_v2.csv').open()))
    if not a.download:
        for r in rows: print(r['slot_id'],r['source_candidate_url'])
        print('Dry run only. No network calls.'); return
    if not a.personal_use_confirmed: parser.error('Review https://www.hdfc.bank.in/useful-links/website-usage-terms first; use --personal-use-confirmed only if applicable.')
    log=[]; out=ROOT/'data/processed/acquisition'/f'hdfc_v2_{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")}.json'; out.parent.mkdir(parents=True,exist_ok=True)
    session=requests.Session(); session.headers['User-Agent']=UA
    try:
        response=session.get('https://www.hdfc.bank.in/robots.txt',timeout=30,allow_redirects=False)
        if response.status_code!=200: raise RuntimeError(f'robots.txt HTTP {response.status_code}')
        if not any(line.lower().startswith('user-agent:') for line in response.text.splitlines()): raise RuntimeError('Unexpected robots.txt response')
        robots=RobotFileParser(); robots.parse(response.text.splitlines())
    except Exception as e:
        out.write_text(json.dumps({'entries':[], 'stop_reason':str(e), 'cloud_ingestion_allowed':False,'identity_verified':0,'rights_cleared':0},indent=2))
        print('Stopped: robots.txt unavailable or invalid:',e); print('Log:',out.relative_to(ROOT)); return
    for r in rows:
        url=r['source_candidate_url']; dest=ROOT/r['expected_local_path']; entry={'slot_id':r['slot_id'],'url':url,'path':r['expected_local_path'],'identity_review':'pending','rights_cleared':False}; stop=False
        tmp=dest.with_suffix('.pdf.part')
        try:
            if dest.exists(): entry['status']='existing_not_overwritten'
            elif not url: entry['status']='unresolved_source_url'
            elif not permitted_url(url) or not robots.can_fetch(UA,url): entry['status']='blocked_by_policy'; stop=True
            else:
                time.sleep(max(3,robots.crawl_delay(UA) or robots.crawl_delay('*') or 0))
                dest.parent.mkdir(parents=True,exist_ok=True)
                with session.get(url,timeout=(20,90),stream=True,allow_redirects=False) as resp:
                    if resp.status_code in (401,403,429) or 300<=resp.status_code<400:
                        stop=True; raise RuntimeError(f'HTTP {resp.status_code}; no bypass or redirect attempted')
                    resp.raise_for_status()
                    total=0
                    with tmp.open('wb') as f:
                        for chunk in resp.iter_content(65536):
                            total+=len(chunk)
                            if total>MAX_BYTES: raise RuntimeError('PDF exceeds size limit')
                            f.write(chunk)
                with tmp.open('rb') as f:
                    if f.read(5)!=b'%PDF-': raise RuntimeError('Not a PDF')
                with pdfplumber.open(tmp) as pdf:
                    if not pdf.pages: raise RuntimeError('Empty PDF')
                    entry['pages']=len(pdf.pages)
                with tmp.open('rb') as f: entry['sha256']=hashlib.file_digest(f,'sha256').hexdigest()
                if dest.exists(): raise RuntimeError('Destination now exists; not overwriting')
                tmp.rename(dest); entry['status']='downloaded_readable_pdf'
        except Exception as e:
            entry['status']='failed'; entry['error']=str(e)
        finally:
            if tmp.exists(): tmp.unlink()
        log.append(entry); print(entry['slot_id'],entry['status'],entry.get('error',''),flush=True)
        out.write_text(json.dumps({'entries':log,'cloud_ingestion_allowed':False,'identity_verified':0,'rights_cleared':0},indent=2))
        if stop: print('Stopping batch; review access restrictions.'); break
    print('Log:',out.relative_to(ROOT))
if __name__=='__main__': main()
