"""Acquire HUL's listed reports for permitted local personal use only; no cloud writes."""
import argparse
import csv
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup
from audit_corpus_inventory import load_manifest, expected_path, inspect_pdf

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://www.hul.co.in'
LEGAL = BASE + '/legal/'
QUARTERS = BASE + '/investors/results-and-presentations/quarterly-results-and-webcasts/'
ANNUALS = BASE + '/investors/annual-reports-and-performance-highlights/annual-reports/'
ARCHIVES = ANNUALS + 'annual-report-archives/'
UA = 'FinLensPersonalResearch/1.0'
MAX_BYTES = 100 * 1024 * 1024

class StopAccess(Exception):
    pass


def official(url, file_ext=None):
    p = urlsplit(url)
    if p.scheme != 'https' or p.netloc != 'www.hul.co.in' or p.query or p.fragment:
        return False
    if file_ext:
        return p.path.startswith('/files/') and p.path.lower().endswith(file_ext)
    return p.path.startswith('/investors/') or p.path == '/robots.txt'


def normalize(text):
    return re.sub(r'\s+', ' ', text.strip()).casefold()


def heading_for(row):
    if row['Period'] == 'FY':
        return 'Annual Report ' + row['FY']
    year = int(row['FY'][:4]) + (row['Period'] == 'Q4')
    month = {'Q1':'June','Q2':'September','Q3':'December','Q4':'March'}[row['Period']]
    return f'{month} Quarterly Results {year}'


def normalize_heading(text):
    return re.sub(r'\s*-\s*', '-', normalize(text))


def resolve(html, page, heading, kind):
    """Match exact period heading and narrowly scoped result links; reject ambiguity."""
    soup = BeautifulSoup(html, 'html.parser')
    target = normalize_heading(heading)
    matches = set()
    for h in soup.find_all(re.compile(r'^h[1-6]$')):
        if normalize_heading(h.get_text(' ', strip=True)) != target:
            continue
        for card in h.parents:
            if card.name in ('body', 'html', '[document]'):
                break
            headings = [normalize_heading(x.get_text(' ', strip=True)) for x in card.find_all(re.compile(r'^h[1-6]$'))]
            if any(x != target and (re.search(r'quarterly results \d{4}', x) or re.match(r'annual report \d{4}', x)) for x in headings):
                break
            found = set()
            for a in card.find_all('a', href=True):
                label = normalize_heading(a.get_text(' ', strip=True))
                # Accessible link label may include file size; never choose presentation/transcript.
                if kind == 'xlsx':
                    good = bool(re.match(r'^results in excel(?:\s*\(|$)', label))
                elif 'quarterly results' in target:
                    good = bool(re.match(r'^results(?:\s*\(|$)', label))
                else:
                    good = bool(re.match(re.escape(target)+r'(?:\s*\(|$)', label)) and 'single page' not in label
                url = urljoin(page, a['href'])
                if good and official(url, '.' + kind):
                    found.add(url)
            if found:
                matches.update(found)
                break
    if len(matches) > 1:
        raise ValueError(f'Ambiguous official links for {heading} ({kind})')
    return next(iter(matches), None)


class Client:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers['User-Agent'] = UA
        self.robots = RobotFileParser()
        with self.session.get(BASE+'/robots.txt', timeout=30, allow_redirects=False) as r:
            if r.status_code != 200 or not re.search(r'^\s*user-agent\s*:', r.text, re.I | re.M):
                raise StopAccess(f'robots.txt unavailable or unexpected (HTTP {r.status_code})')
            self.robots.parse(r.text.splitlines())
        self.delay = max(3, self.robots.crawl_delay(UA) or 0, self.robots.crawl_delay('*') or 0)
        self.cache = {}

    def get(self, url, kind=None):
        if not official(url, '.'+kind if kind else None) or not self.robots.can_fetch(UA, url):
            raise StopAccess('URL not permitted by host/path policy or robots.txt: '+url)
        time.sleep(self.delay)
        r = self.session.get(url, timeout=(20,90), stream=True, allow_redirects=False)
        if r.status_code in (401,403,429) or 300 <= r.status_code < 400:
            r.close()
            raise StopAccess(f'HTTP {r.status_code}; no access bypass or redirect attempted')
        try:
            r.raise_for_status()
        except Exception:
            r.close()
            raise
        return r

    def page(self, url):
        if url not in self.cache:
            with self.get(url) as r:
                self.cache[url] = r.text
        return self.cache[url]


def find_url(client, row, kind):
    heading = heading_for(row)
    if row['Period'] == 'FY':
        if row['FY'] == '2025-26':
            # Official current annual report page lists the full report.
            return BASE+'/files/annual-report-2025-26.pdf', ANNUALS
        pages = [ARCHIVES]
    else:
        pages = [QUARTERS, QUARTERS+'2/', QUARTERS+'3/']
    for page in pages:
        url = resolve(client.page(page), page, heading, kind)
        if url:
            return url, page
    raise ValueError(f'No unambiguous listed {kind} link for {heading}')


def inspect_file(path, kind):
    if kind == 'pdf':
        sha, pages, size = inspect_pdf(path)
        return {'sha256':sha, 'pages':pages, 'bytes':size}
    from openpyxl import load_workbook
    # File object allows validation of .part suffix, without executing macros or formulas.
    with path.open('rb') as f:
        wb = load_workbook(f, read_only=True, data_only=True, keep_links=False)
        try:
            if not wb.sheetnames:
                raise ValueError('Empty workbook')
            sheets = list(wb.sheetnames)
        finally:
            wb.close()
    with path.open('rb') as f:
        sha = hashlib.file_digest(f, 'sha256').hexdigest()
    return {'sha256':sha, 'sheets':sheets, 'bytes':path.stat().st_size}


def destination(row, kind):
    path = expected_path(ROOT,row)
    if kind == 'xlsx':
        path = path.parent.parent / 'quarterly_results_excel' / (row['Slot ID']+'.xlsx')
    return path


def acquire(client, row, kind):
    dest = destination(row,kind)
    entry = {'slot_id':row['Slot ID'], 'format':kind, 'path':str(dest.relative_to(ROOT)), 'identity_review':'pending', 'rights_cleared':False}
    if dest.exists():
        entry.update(inspect_file(dest,kind), status='existing_readable_not_overwritten')
        return entry
    url, page = find_url(client,row,kind)
    entry.update(url=url, archive_url=page)
    dest.parent.mkdir(parents=True,exist_ok=True)
    tmp = dest.with_suffix(dest.suffix+'.part')
    if tmp.exists():
        raise ValueError('Existing partial file; inspect/remove manually')
    try:
        with client.get(url, kind) as r, tmp.open('xb') as f:
            total=0
            for block in r.iter_content(65536):
                total += len(block)
                if total > MAX_BYTES:
                    raise ValueError('File exceeds size cap')
                f.write(block)
        entry.update(inspect_file(tmp,kind))
        # Atomic no-overwrite publication on the same filesystem.
        dest.hardlink_to(tmp)
        entry['status']='downloaded_readable_'+kind
        return entry
    finally:
        tmp.unlink(missing_ok=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--download',action='store_true')
    p.add_argument('--personal-use-confirmed',action='store_true')
    p.add_argument('--include-excel',action='store_true')
    args=p.parse_args()
    rows=[r for r in load_manifest(ROOT/'data/corpus_manifest_p0_v1.csv') if r['Ticker']=='HINDUNILVR']
    jobs=[(r,'pdf') for r in rows] + ([(r,'xlsx') for r in rows if r['Period']!='FY'] if args.include_excel else [])
    if not args.download:
        for row,kind in jobs:
            print(row['Slot ID'],kind,'existing' if destination(row,kind).exists() else 'missing', heading_for(row))
        print('Dry run only. No network calls.'); return
    if not args.personal_use_confirmed:
        p.error('Review '+LEGAL+' and confirm permitted local personal noncommercial use first.')
    out=ROOT/'data/processed/acquisition/hul_v1.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    entries=[]
    def save():
        out.write_text(json.dumps({'entries':entries,'identity_verified':0,'rights_cleared':0,'cloud_ingestion_allowed':False},indent=2)+'\n')
    try:
        client=Client()
    except Exception as exc:
        entries.append({'status':'stopped','error':str(exc)}); save(); print('Stopped:',exc); return
    for row,kind in jobs:
        stop=False
        try:
            entry=acquire(client,row,kind)
        except Exception as exc:
            stop=isinstance(exc,StopAccess)
            entry={'slot_id':row['Slot ID'],'format':kind,'status':'blocked' if stop else 'failed','error':str(exc)}
        entries.append(entry); save()
        print(row['Slot ID'],kind,entry['status'],entry.get('error',''),flush=True)
        if stop:
            print('Stopped; review access restrictions.'); break
    print('Log:',out.relative_to(ROOT))

if __name__=='__main__':
    main()
