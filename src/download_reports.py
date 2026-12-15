"""Download the ten FinLens sample PDFs for local testing only.

Default: show plan. --download: only after checking source terms for local use.
No extraction, uploads, credentials, or database writes.
"""
import argparse
import csv
import hashlib
import os
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import pdfplumber
import requests

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'data' / 'sample_download_manifest.csv'
RAW = ROOT / 'data' / 'raw'
LOG = RAW / 'sample_download_log.csv'
AGENT = 'FinLensResearch'
HOSTS = {
    'HDFCBANK': {'www.hdfc.bank.in', 'hdfc.bank.in'},
    'TCS': {'www.tcs.com', 'tcs.com'},
    'HINDUNILVR': {'www.hul.co.in', 'hul.co.in'},
    'RELIANCE': {'www.ril.com', 'ril.com'},
    'MARUTI': {'www.marutisuzuki.com', 'marutisuzuki.com'},
}
LIMIT = 150 * 1024 * 1024
FIELDS = ['slot_id', 'ticker', 'fy', 'period', 'source_url', 'final_url',
          'status', 'local_path', 'bytes', 'sha256', 'pages', 'detail']


def check_url(url, ticker):
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or parsed.hostname not in HOSTS[ticker]
            or parsed.username or parsed.password or parsed.port not in (None, 443)):
        raise ValueError(f'URL outside approved company hosts: {url}')
    return parsed


class Downloader:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers['User-Agent'] = AGENT + '/0.1 (local research sample)'
        self.robots = {}
        self.last_request = {}

    def get(self, url, ticker):
        parsed = check_url(url, ticker)
        host = parsed.hostname
        # At least two seconds between requests to the same host.
        delay = 2.0
        rules = self.robots.get(host)
        if rules is not None:
            delay = max(delay, rules.crawl_delay(AGENT) or 0)
            rate = rules.request_rate(AGENT)
            if rate and rate.requests:
                delay = max(delay, rate.seconds / rate.requests)
        time.sleep(max(0, delay - (time.monotonic() - self.last_request.get(host, 0))))
        self.last_request[host] = time.monotonic()
        return self.session.get(url, stream=True, timeout=(15, 60), allow_redirects=False)

    def permitted(self, url, ticker):
        parsed = check_url(url, ticker)
        host = parsed.hostname
        if host not in self.robots:
            robots_url = f'https://{host}/robots.txt'
            rules = RobotFileParser(robots_url)
            # Do not bypass blocked or ambiguous robots responses.
            with self.get(robots_url, ticker) as r:
                if r.status_code in (404, 410):
                    rules.parse([])
                elif r.status_code == 200:
                    body = bytearray()
                    for block in r.iter_content(16384):
                        body.extend(block)
                        if len(body) > 1024 * 1024:
                            raise ValueError('robots.txt too large; review manually')
                    text = body.decode('utf-8-sig', errors='replace')
                    if '<html' in text.lower():
                        raise ValueError('robots.txt returned HTML; review manually')
                    rules.parse(text.splitlines())
                else:
                    raise ValueError(f'robots.txt HTTP {r.status_code}; review manually')
            self.robots[host] = rules
        if not self.robots[host].can_fetch(AGENT, url):
            raise ValueError('robots.txt disallows this download; do not bypass')

    def download(self, url, ticker, temp):
        for _ in range(5):
            self.permitted(url, ticker)
            with self.get(url, ticker) as r:
                if r.is_redirect:
                    url = urljoin(url, r.headers['Location'])
                    check_url(url, ticker)
                    continue
                if r.status_code != 200:
                    raise ValueError(f'HTTP {r.status_code}; review source or access restrictions')
                size = 0
                with temp.open('wb') as f:
                    for block in r.iter_content(128 * 1024):
                        size += len(block)
                        if size > LIMIT:
                            raise ValueError('File exceeds 150 MiB sample limit')
                        f.write(block)
                return url
        raise ValueError('Too many redirects; review manually')


def inspect_pdf(path):
    with path.open('rb') as f:
        if not f.read(1024).startswith(b'%PDF-'):
            raise ValueError('Not a PDF (possibly an HTML error or login page)')
        f.seek(0)
        checksum = hashlib.file_digest(f, 'sha256').hexdigest()
    with pdfplumber.open(path) as pdf:
        pages = len(pdf.pages)
        if not pages:
            raise ValueError('PDF has no pages')
        # Force basic first-page parsing; content accuracy is checked in Step 22.
        _ = pdf.pages[0].width
    return path.stat().st_size, checksum, pages


def save_log(results):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    temp = LOG.with_suffix('.tmp')
    with temp.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(results)
    os.replace(temp, LOG)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true',
                        help='Download locally after checking source terms and restrictions.')
    args = parser.parse_args()
    with MANIFEST.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    print(f'Sample entries: {len(rows)}')
    if not args.download:
        for row in rows:
            print(row['Slot ID'], '|', row['Direct evidence URL'])
        print('\nPlan only. No documents downloaded.')
        return
    downloader = Downloader()
    results = []
    try:
        for row in rows:
            slot, ticker, fy, period = (row[k] for k in ('Slot ID', 'Ticker', 'FY', 'Period'))
            url = row['Direct evidence URL']
            kind = 'annual_reports' if row['Document type'] == 'Annual report' else 'quarterly_results'
            target = RAW / ticker / fy / kind / f'{slot}.pdf'
            temp = target.with_suffix('.part')
            result = dict(slot_id=slot, ticker=ticker, fy=fy, period=period,
                          source_url=url, final_url='', status='', local_path='',
                          bytes='', sha256='', pages='', detail='')
            try:
                check_url(url, ticker)
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    size, sha, pages = inspect_pdf(target)
                    result['status'] = 'already_present'
                    result['detail'] = 'Existing PDF; no network request; verify source identity manually.'
                else:
                    result['final_url'] = downloader.download(url, ticker, temp)
                    size, sha, pages = inspect_pdf(temp)
                    os.replace(temp, target)
                    result['status'] = 'downloaded'
                result.update(local_path=str(target.relative_to(ROOT)), bytes=size,
                              sha256=sha, pages=pages)
            except Exception as exc:
                result['status'] = 'failed'
                result['detail'] = str(exc)
            finally:
                temp.unlink(missing_ok=True)
            results.append(result)
            save_log(results)
            print(f"{slot}: {result['status']}" + (f" | {result['pages']} pages" if result['pages'] else f" | {result['detail']}"))
    finally:
        downloader.session.close()
    ok = sum(r['status'] in {'downloaded', 'already_present'} for r in results)
    print(f'\nSummary: {ok}/{len(rows)} readable PDFs; {len(rows)-ok} failed.')
    print(f'Log: {LOG.relative_to(ROOT)}')
    print('Local file checks only. Source identity, rights and extraction still need review.')


if __name__ == '__main__':
    main()
