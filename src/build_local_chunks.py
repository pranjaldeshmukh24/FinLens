"""Step 31: build local chunks from the exact approved FinLens pilot snapshot."""
import argparse
import collections
import fcntl
import hashlib
import json
import shutil
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

try:
    from . import build_bounded_approval_manifest as approval
except ImportError:
    import build_bounded_approval_manifest as approval

prep = approval.prep
dashboard = approval.dashboard
OUTPUT = prep.OUTPUT / 'local_chunks_v1'
MANIFEST_DIGEST = '05ac8bb39d71eb10fc3c2e4a5a4fac9e0998f9107ec9e596a796db29074cb1b9'
VERSION = 'mvp-local-chunk-v1'
require = prep.require


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate_snapshot(packet, state, review_summary, manifest, summary):
    expected, expected_summary = approval.construct(packet, state, review_summary)
    require(approval.same(manifest, expected), 'Approval manifest differs from reconstructed authorization.')
    require(approval.same(summary, expected_summary), 'Approval summary differs from reconstructed authorization.')
    require(prep.canonical_hash(manifest) == MANIFEST_DIGEST, 'Approval manifest differs from the Step 30B.3 approved snapshot.')
    return manifest


def make_chunks(packet, manifest):
    require(prep.canonical_hash(manifest) == MANIFEST_DIGEST, 'Approval manifest digest mismatch.')
    require(manifest.get('version') == approval.VERSION and manifest.get('approval_scope') == 'pilot_only_local_retrieval', 'Invalid approval scope.')
    require(prep.canonical_hash(packet) == manifest['packet_sha256'] == approval.PACKET_DIGEST, 'Pilot packet digest mismatch.')
    require(manifest.get('independent_human_review') is False and manifest.get('verified_facts') == 0 and manifest.get('legacy_cli_run_excluded') is True, 'Invalid review provenance.')
    entries = prep.index_records(manifest['entries'])
    rows = prep.index_records([r['metadata'] for r in packet])
    require(len(entries) == 15 and set(entries) == set(rows), 'Pilot approval IDs mismatch.')
    chunks = []
    for r in packet:
        m, c = r['metadata'], r['candidate']
        e = entries[m['evidence_id']]
        require(e.get('approved_for_local_retrieval') is True and e.get('verified_fact') is False, 'Local approval missing or unexpected fact verification.')
        require(all(e.get(k) is False for k in prep.FLAGS if k != 'approved_for_local_retrieval'), 'Unexpected restricted permission.')
        require(m['review_status'] == prep.ELIGIBLE and not m['hold_reasons'], 'Held or ineligible evidence.')
        require(all(e.get(k) == v for k,v in m.items() if k != 'approved_for_local_retrieval'), 'Approval metadata mismatch.')
        require(all(c.get(k) == v for k,v in m.items()), 'Candidate metadata mismatch.')
        require(r['candidate_sha256'] == e['candidate_sha256'] == prep.canonical_hash(c), 'Candidate hash mismatch.')
        require(e.get('review_decision') == 'source_match_reported' and e.get('reviewer_type') == 'project_owner_self_review' and e.get('review_method') == dashboard.VERSION, 'Unexpected review decision.')
        source = c['source_record']
        body = {'version':VERSION, 'evidence_id':m['evidence_id'], 'candidate_sha256':r['candidate_sha256'],
                'decision_sha256':e['decision_sha256'], 'manifest_sha256':MANIFEST_DIGEST,
                'ticker':m['ticker'], 'evidence_type':m['evidence_type'], 'slot_id':m['slot_id'],
                'source_path':m['source_path'], 'source_sha256':m['source_sha256'], 'locator':m['locator'],
                'basis':m['basis'], 'allowed_mode':m['allowed_mode'],
                'review_method':e['review_method'], 'reviewer_type':e['reviewer_type'],
                'approved_for_local_retrieval':True, 'verified_fact':False,
                **{k:False for k in prep.FLAGS if k != 'approved_for_local_retrieval'}}
        if m['evidence_type'] == 'narrative':
            require(m['allowed_mode'] == 'attributed_company_commentary_only', 'Wrong narrative mode.')
            passage = source.get('text')
            require(nonempty(passage), 'Narrative passage missing.')
            require(source.get('characters') == len(passage), 'Passage length mismatch.')
            require(source.get('passage_sha256') == hashlib.sha256(passage.encode('utf-8')).hexdigest(), 'Passage digest mismatch.')
            body.update(chunk_kind='narrative_passage', retrieval_lane='semantic_commentary',
                        financial_year=m['financial_year'], topic=m['topic'], category=m['category'],
                        passage_sha256=source['passage_sha256'], extraction_method=source['method'],
                        source_bbox=source.get('bbox'), text=passage)
        else:
            require(m['evidence_type'] in ('quarterly','annual') and m['allowed_mode'] == 'exact_as_reported_lookup_only', 'Wrong financial mode.')
            value = c.get('value')
            require(nonempty(value), 'Financial value missing.')
            try:
                require(Decimal(value).is_finite(), 'Nonfinite financial value.')
            except InvalidOperation as exc:
                raise ValueError('Invalid financial value.') from exc
            require(m['unit'] == 'INR crore', 'Unexpected normalized unit.')
            require(type(m['duration_months']) is int and ((m['period_kind']=='point_in_time' and m['duration_months']==0) or (m['period_kind']=='duration' and m['duration_months']>0)), 'Inconsistent duration and period kind.')
            review = source.get('source_review') or {}
            label = source.get('source_label') or source.get('source_text_line')
            require(nonempty(label), 'Missing source label or row.')
            # Never invent original units or values when absent in the source metadata.
            original_value = source.get('original_value') or review.get('original_value') or review.get('source_value')
            original_unit = source.get('original_unit') or review.get('original_unit') or review.get('unit')
            require(nonempty(original_value) and nonempty(original_unit), 'Original financial value/unit missing.')
            fields = {k:m[k] for k in ('metric','literal_metric','period_end','duration_months','period_kind','unit','operations_scope','reporting_version')}
            fields.update(value=value, original_value=original_value, original_unit=original_unit, source_label_or_row=label)
            lookup = {k:body[k] for k in ('ticker','basis','evidence_type')}
            lookup.update({k:fields[k] for k in ('metric','period_end','duration_months','period_kind','unit','operations_scope','reporting_version')})
            # Exact lookup consumes typed fields, not vector similarity or generated numbers.
            text = '\n'.join(f'{k}: {v}' for k,v in {**lookup, 'value':value,'original_value':original_value,'original_unit':original_unit,'source_label_or_row':label}.items())
            body.update(chunk_kind='structured_financial_record', retrieval_lane='exact_financial_lookup',
                        lookup_key=lookup, **fields, text=text)
        body['characters'] = len(body['text'])
        body['text_sha256'] = hashlib.sha256(body['text'].encode('utf-8')).hexdigest()
        body['chunk_id'] = prep.canonical_hash(body)
        chunks.append(body)
    require(len({c['chunk_id'] for c in chunks}) == 15, 'Duplicate chunk ID.')
    require(len({prep.canonical_hash(c['lookup_key']) for c in chunks if 'lookup_key' in c}) == 10, 'Duplicate financial lookup key.')
    counts = dict(collections.Counter(c['chunk_kind'] for c in chunks))
    require(counts == {'structured_financial_record':10,'narrative_passage':5}, 'Unexpected chunk distribution.')
    summary = {'version':'mvp-local-chunk-summary-v1','manifest_sha256':MANIFEST_DIGEST,
               'packet_sha256':manifest['packet_sha256'], 'chunks':len(chunks), 'by_kind':counts,
               'by_company':dict(collections.Counter(c['ticker'] for c in chunks)),
               'approved_evidence_ids':len(entries), 'unreviewed_excluded':236,'held_excluded':45,
               'narrative_passages_split':0,'overlap_characters':0,
               'max_narrative_characters':max(c['characters'] for c in chunks if c['chunk_kind']=='narrative_passage'),
               'chunks_sha256':prep.canonical_hash(chunks),'source_files_hash_checked':75,
               'approved_for_local_retrieval':15,'approved_for_ingestion':0,'verified_facts':0,
               'calculation_allowed':0,'cross_period_calculation_allowed':0,'cross_company_comparison_allowed':0,
               'cloud_ingestion_allowed':False,'independent_human_review':False,'network_calls':0,
               'embeddings_generated':0,'vector_records_written':0}
    return chunks, summary


def build(root):
    out = root / OUTPUT
    review = root / dashboard.OUTPUT
    require(review.is_dir(), 'Missing dashboard review directory.')
    with (review/'.review.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        require(not out.exists(), 'Chunk output already exists; preserve the existing run.')
        source = root / prep.PROPOSAL
        require(prep.file_hash(source/'eligible_candidates.json') == approval.ELIGIBLE_DIGEST, 'Eligible candidate file changed.')
        require(prep.file_hash(source/'held_candidates.json') == approval.HELD_DIGEST, 'Held candidate file changed.')
        packet = approval.pilot.load_packet(root)
        state = dashboard.read_state(root, packet)
        saved = prep.read_json(review/'summary.json')
        manifest = prep.read_json(root/approval.OUTPUT/'approval_manifest.json')
        summary = prep.read_json(root/approval.OUTPUT/'summary.json')
        validate_snapshot(packet,state,saved,manifest,summary)
        chunks,result = make_chunks(packet,manifest)
        temp = Path(tempfile.mkdtemp(prefix='.chunks-', dir=out.parent))
        try:
            dashboard.atomic_json(temp/'chunks.json',chunks)
            dashboard.atomic_json(temp/'summary.json',result)
            temp.rename(out)
        finally:
            if temp.exists(): shutil.rmtree(temp)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-use-confirmed',action='store_true')
    args = parser.parse_args()
    if not args.local_use_confirmed:
        parser.error('Local use confirmation is required.')
    try:
        print(json.dumps(build(Path.cwd().resolve()),indent=2))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1,f'STOP: {exc}\n')

if __name__ == '__main__':
    main()
