"""Step 30B.1: local-only evidence review preparation. Never approves evidence."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

PROPOSAL = Path('data/processed/extraction/mvp_evidence_v1')
OUTPUT = Path('data/processed/extraction/mvp_evidence_approval_v1')
QUEUE_DIGEST = 'f113f4351a9b7a1900eb685e0527482db007c470aaafbc014a8f93adc0b78e7b'
ELIGIBLE = 'eligible_for_local_approval_review'
HELD = 'held_pending_resolution'
FLAGS = ('approved_for_local_retrieval', 'approved_for_ingestion', 'calculation_allowed', 'cross_period_calculation_allowed', 'cross_company_comparison_allowed', 'cloud_ingestion_allowed', 'independent_human_review')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def file_hash(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def index_records(rows):
    require(isinstance(rows, list) and all(isinstance(r, dict) for r in rows), 'Expected a list of evidence objects.')
    out = {}
    for r in rows:
        key = r.get('evidence_id')
        require(isinstance(key, str) and len(key) == 64 and all(c in '0123456789abcdef' for c in key), 'Missing or invalid evidence_id.')
        require(key not in out, 'Duplicate evidence_id.')
        out[key] = r
    return out


def candidate_rows(obj):
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        matches = [v for v in obj.values() if isinstance(v, list) and v and all(isinstance(r, dict) and 'evidence_id' in r for r in v)]
        if len(matches) == 1:
            return matches[0]
    raise ValueError('Unrecognized candidate file structure; no review packet written. Inspect the local schema before proceeding.')


def validate_queue(queue, summary):
    require(canonical_hash(queue) == QUEUE_DIGEST, 'Review queue differs from the uploaded Step 30A snapshot. Stop and reconcile.')
    require(summary.get('version') == 'mvp-evidence-proposal-v1', 'Unexpected proposal version.')
    idx = index_records(queue)
    require(len(idx) == summary.get('candidates') == 296, 'Candidate count mismatch.')
    statuses = collections.Counter(r['review_status'] for r in queue)
    require(dict(statuses) == summary.get('statuses') == {ELIGIBLE:251, HELD:45}, 'Status count mismatch.')
    require(dict(collections.Counter(r['evidence_type'] for r in queue)) == summary.get('by_type'), 'Evidence type count mismatch.')
    require(all(summary.get(k) == 0 for k in ('approved_for_local_retrieval','approved_for_ingestion','calculation_allowed','verified_facts','network_calls')), 'Proposal summary has nonzero restricted permissions or activity.')
    require(summary.get('cloud_ingestion_allowed') is False, 'Cloud ingestion enabled.')
    for r in queue:
        require(all(r.get(k) is False for k in FLAGS), 'Unexpected enabled or missing evidence permission.')
        require(bool(r['hold_reasons']) == (r['review_status'] == HELD), 'Hold reasons inconsistent with status.')
        expected = 'attributed_company_commentary_only' if r['evidence_type']=='narrative' else 'exact_as_reported_lookup_only'
        require(r['allowed_mode'] == expected, 'Unexpected retrieval mode.')
    return idx


def verify_sources(root, rows):
    sources = {}
    for r in rows:
        rel, digest = r['source_path'], r['source_sha256']
        require(rel not in sources or sources[rel] == digest, 'Conflicting source hashes.')
        sources[rel] = digest
    require(len(sources) == 75, 'Expected 75 distinct source files.')
    raw = (root / 'data/raw').resolve()
    for rel, expected in sources.items():
        p = (root / rel).resolve()
        require(not Path(rel).is_absolute() and p.is_relative_to(raw), 'Source is outside data/raw.')
        require(p.is_file(), f'Missing source: {rel}')
        require(file_hash(p) == expected, f'Source hash mismatch: {rel}')
    return len(sources)


def bind_candidates(queue_idx, candidate_obj):
    candidates = index_records(candidate_rows(candidate_obj))
    expected = {k for k,r in queue_idx.items() if r['review_status'] == ELIGIBLE}
    require(set(candidates) == expected, 'Eligible candidate file IDs do not exactly match the eligible review queue.')
    for key, candidate in candidates.items():
        meta = queue_idx[key]
        for field in ('ticker','slot_id','source_path','source_sha256','basis','evidence_type','review_status','allowed_mode','metric','period_end','duration_months','period_kind','unit','operations_scope','reporting_version','financial_year','topic','category','locator','hold_reasons',*FLAGS):
            if field in candidate and field in meta:
                require(candidate[field] == meta[field], f'Candidate metadata mismatch: {key} {field}')
        require(not any(candidate.get(k) is True for k in FLAGS), 'Candidate has an enabled restricted permission.')
    return candidates


def profile(candidates):
    # Field names/types only; no source content or financial values.
    result = {}
    for r in candidates.values():
        fields = result.setdefault(r.get('evidence_type','unspecified'), {})
        for key, val in r.items():
            types = fields.setdefault(key,{})
            name = type(val).__name__
            types[name] = types.get(name,0)+1
    return result


def prepare(root):
    src = root / PROPOSAL
    queue = read_json(src/'review_queue.json')
    summary = read_json(src/'summary.json')
    idx = validate_queue(queue,summary)
    sources = verify_sources(root,queue)
    candidate_file = src/'eligible_candidates.json'
    candidates = bind_candidates(idx,read_json(candidate_file))
    held = index_records(candidate_rows(read_json(src/'held_candidates.json')))
    require(set(held) == {k for k,r in idx.items() if r['review_status']==HELD}, 'Held candidate IDs mismatch.')
    require(not any(r.get(k) is True for r in held.values() for k in FLAGS), 'Held candidate has an enabled restricted permission.')
    # First candidate per company and evidence type, deterministic, not statistically representative.
    sample = {}
    for key, meta in idx.items():
        if key in candidates:
            sample.setdefault((meta['ticker'],meta['evidence_type']),key)
    packet = [{'metadata':idx[key], 'candidate':candidates[key], 'candidate_sha256':canonical_hash(candidates[key]), 'decision':'pending'} for key in sample.values()]
    result = {'version':'mvp-local-approval-review-v1', 'queue_sha256':canonical_hash(queue), 'eligible_candidate_file_sha256':file_hash(candidate_file), 'held_candidate_file_sha256':file_hash(src/'held_candidates.json'), 'source_files_hash_checked':sources, 'eligible_candidates':len(candidates), 'held_excluded':len(held), 'pilot_review_records':len(packet), 'pilot_selection':'first eligible record per company and evidence type', 'approved_for_local_retrieval':0, 'approved_for_ingestion':0, 'calculation_allowed':0, 'verified_facts':0, 'cloud_ingestion_allowed':False,'network_calls':0}
    out = root / OUTPUT
    require(not out.exists(), f'Output directory already exists: {out}. Preserve it; do not overwrite a review run.')
    out.mkdir(parents=True)
    write_json(out/'pilot_review_packet.json',packet)
    write_json(out/'schema_profile.json',profile(candidates))
    write_json(out/'summary.json',result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-use-confirmed',action='store_true',help='Confirm you have applicable permission for local processing; not a source accuracy approval.')
    args=parser.parse_args()
    if not args.local_use_confirmed:
        parser.error('Local use confirmation is required.')
    try:
        print(json.dumps(prepare(Path.cwd().resolve()),indent=2))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f'STOP: {exc}\n')


if __name__=='__main__':
    main()
