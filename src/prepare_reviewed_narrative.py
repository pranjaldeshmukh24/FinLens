"""Build local, source-bound narrative passages; no ingestion or global page approval."""
import argparse
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

import pdfplumber

VERSION = 'narrative-reviewed-passages-v1'
PACKET = Path('data/processed/extraction/annual_narrative_review_v1/FinLens_Narrative_Review.zip')
REGISTER = Path(__file__).with_name('narrative_passage_register.json')
OUT = Path('data/processed/extraction/reviewed_narrative_v1')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def normalize(text):
    return re.sub(r'\s+', ' ', text).strip()


def checked_source(root, relative, expected):
    path = (root / relative).resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file(), 'Missing or unsafe source path')
    require(digest(path.read_bytes()) == expected, f'Original source hash mismatch: {relative}')
    return path


def checked_passage(entry, candidate, page):
    require(candidate['candidate_id'] == entry['candidate_id'] and candidate['slot_id'] == entry['slot_id']
            and candidate['pdf_page'] == entry['pdf_page'] and candidate['source_sha256'] == entry['source_sha256'],
            'Passage source metadata mismatch')
    require(digest(candidate['text'].encode()) == entry['text_sha256'] == candidate['text_sha256'], 'Candidate text hash mismatch')
    if entry['method'] == 'pdfplumber_crop':
        bbox = entry['bbox']
        require(len(bbox) == 4 and 0 <= bbox[0] < bbox[2] <= page.width and 0 <= bbox[1] < bbox[3] <= page.height, 'Invalid crop bounds')
        text = normalize(page.crop(tuple(bbox)).extract_text() or '')
    elif entry['method'] == 'reviewed_text_slice':
        start, end = entry['start'], entry['end']
        require(0 <= start < end <= len(candidate['text']), 'Invalid text slice')
        text = normalize(candidate['text'][start:end])
    else:
        raise ValueError('Unknown extraction method')
    require(len(text) == entry['characters'] and digest(text.encode()) == entry['passage_sha256'], 'Reviewed passage differs; investigate rather than bypass')
    return text


def inspect_packet(packet, register, root=None):
    """root=None is a packet-only diagnostic used by tests; CLI always checks originals."""
    require(register['version'] == VERSION, 'Wrong register version')
    require(digest(packet.read_bytes()) == register['packet_sha256'], 'Review packet hash mismatch')
    records, originals = [], set()
    with zipfile.ZipFile(packet) as z:
        manifest = json.loads(z.read('manifest.json'))
        selected_bytes = z.read('selected_text.json')
        require(digest(selected_bytes) == manifest['selected_text_sha256'], 'Packet text hash mismatch')
        selected = json.loads(selected_bytes)
        candidates = {c['candidate_id']: c for c in selected}
        require(len(candidates) == len(selected) == manifest['sample_pages'] == 59, 'Packet candidate count mismatch')
        reports = {r['slot_id']: r for r in manifest['reports']}
        require(len(reports) == len(manifest['reports']) == 15, 'Packet report count mismatch')
        for r in reports.values():
            require(digest(z.read(r['packet_file'])) == r['packet_sha256'], 'Packet PDF hash mismatch')
            require(r['render_checks_passed'] == len(r['page_map']), 'Missing prior render verification')
        require(sum(len(r['page_map']) for r in reports.values()) == 59, 'Packet page count mismatch')
        for c in selected:
            require(digest(c['text'].encode()) == c['text_sha256'], 'Candidate text hash mismatch')
            require(c['approved_for_ingestion'] is False, 'Unexpected prior approval')
        for entry in register['entries']:
            c = candidates[entry['candidate_id']]
            r = reports[entry['slot_id']]
            require(c['source_path'] == r['source_path'] and c['source_sha256'] == r['source_sha256'], 'Original source metadata mismatch')
            if root is not None and r['slot_id'] not in originals:
                checked_source(root, r['source_path'], r['source_sha256'])
                originals.add(r['slot_id'])
            matching = [p for p in r['page_map'] if p['candidate_id'] == c['candidate_id']]
            require(len(matching) == 1 and matching[0]['original_pdf_page'] == entry['pdf_page'], 'Page mapping mismatch')
            with pdfplumber.open(io.BytesIO(z.read(r['packet_file']))) as pdf:
                require(len(pdf.pages) == len(r['page_map']), 'Packet PDF page count mismatch')
                text = checked_passage(entry, c, pdf.pages[matching[0]['packet_page']-1])
            record_id = digest(f"{VERSION}|{entry['candidate_id']}|{entry['passage_sha256']}".encode())
            records.append({**entry, 'passage_id': record_id, 'text': text, 'source_path': c['source_path'],
                            'financial_year': entry['slot_id'].split('-',1)[1][:7], 'ticker': entry['slot_id'].split('-')[0],
                            'status':'source_reviewed_local_candidate', 'original_page_status':c['status'],
                            'approved_for_ingestion':False, 'calculation_allowed':False, 'verified_facts':0,
                            'cloud_ingestion_allowed':False})
    require(len(records)==11 and len({r['passage_id'] for r in records})==len(records), 'Unexpected or duplicate passages')
    require(len({r['ticker'] for r in records}) == 5, 'Company coverage mismatch')
    if root is not None:
        require(len(originals)==6, 'Original source coverage mismatch')
    return records, len(originals)


def build(root):
    register = json.loads(REGISTER.read_text())
    records, originals = inspect_packet(root/PACKET, register, root)
    summary = {'version':VERSION, 'packet_reports':15, 'packet_pages':59,
               'visually_reviewed_pages':6, 'remaining_sample_pages_not_visually_reviewed':53,
               'source_files_hash_checked':originals, 'passages':len(records),
               'by_company':dict(Counter(r['ticker'] for r in records)),
               'by_method':dict(Counter(r['method'] for r in records)),
               'by_category':dict(Counter(r['category'] for r in records)),
               'approved_for_ingestion':0, 'verified_facts':0, 'cloud_ingestion_allowed':False, 'network_calls':0}
    target = root/OUT
    target.mkdir(parents=True,exist_ok=True)
    for name,obj in [('summary.json',summary),('reviewed_passages.json',records),
                     ('passage_review.json',[{k:v for k,v in r.items() if k!='text'} for r in records]),
                     ('visual_findings.json',register['visual_page_findings'])]:
        (target/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return summary


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-use-confirmed',action='store_true')
    args=parser.parse_args()
    if not args.local_use_confirmed:
        parser.error('Confirm applicable local usage before running')
    print(json.dumps(build(Path.cwd()),indent=2))
    print(f'Output: {OUT}')
