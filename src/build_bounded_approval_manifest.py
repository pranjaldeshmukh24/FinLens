"""Step 30B.3: authorize only explicitly reviewed pilot evidence for local lookup."""
import argparse
import collections
import fcntl
import json
import shutil
import tempfile
from pathlib import Path

try:
    from . import pilot_review_dashboard as dashboard
except ImportError:
    import pilot_review_dashboard as dashboard

prep = dashboard.prep
pilot = dashboard.pilot
OUTPUT = prep.OUTPUT / 'bounded_local_approval_v1'
PACKET_DIGEST = '5b65c0dd414f925ed13d1f1176fa45d403e8c1f15c043ae7e1e52383a115b5bb'
ELIGIBLE_DIGEST = '0eb4b9836d3c4f7b3bae79b437b66d6c9e844974edbb444e4ede9012c2238a1b'
HELD_DIGEST = 'ce2820c37d8f238428a4dba442ba484a9d65f80f6713e520d10f0e7d7294ac80'
COMPANIES = {'HDFCBANK', 'HINDUNILVR', 'MARUTI', 'RELIANCE', 'TCS'}
TYPES = {'annual', 'quarterly', 'narrative'}
VERSION = 'mvp-bounded-local-approval-v1'


def require(condition, message):
    prep.require(condition, message)


def same(a, b):
    return prep.canonical_hash(a) == prep.canonical_hash(b)


def construct(packet, state, saved_summary):
    digest = prep.canonical_hash(packet)
    require(digest == PACKET_DIGEST, 'Pilot packet differs from the completed review snapshot.')
    require(len(packet) == 15, 'Expected exactly 15 pilot records.')
    pairs = [(r['metadata']['ticker'], r['metadata']['evidence_type']) for r in packet]
    require(set(pairs) == {(c,t) for c in COMPANIES for t in TYPES}, 'Pilot coverage mismatch.')
    rows = prep.index_records([r['metadata'] for r in packet])
    decisions = prep.index_records(state['decisions'])
    require(set(rows) == set(decisions), 'Incomplete or mismatched review decisions.')
    require(state['version'] == dashboard.VERSION and state['packet_sha256'] == digest,
            'Wrong review version or packet hash.')
    expected_summary = dashboard.summary(state, len(packet))
    require(same(saved_summary, expected_summary), 'Saved summary differs from review state.')
    require(expected_summary['review_complete'] and expected_summary['source_match_reported'] == 15
            and expected_summary['held_by_reviewer'] == expected_summary['skipped'] == 0,
            'The completed dashboard snapshot is not the reported 15-pass review. Stop and reconcile.')
    entries = []
    for r in packet:
        m, c = r['metadata'], r['candidate']
        d = decisions[m['evidence_id']]
        require(m['review_status'] == prep.ELIGIBLE and m['hold_reasons'] == [], 'Ineligible evidence.')
        require(all(m.get(k) is False and c.get(k) is False and d.get(k) is False for k in prep.FLAGS),
                'Unexpected candidate, metadata or decision permission.')
        require(r['decision'] == 'pending' and r['candidate_sha256'] == prep.canonical_hash(c),
                'Candidate content changed.')
        require(all(k in c and c[k] == m[k] for k in m), 'Candidate metadata mismatch.')
        require(d['decision'] == 'source_match_reported' and d.get('source_checked_confirmation') is True
                and d.get('reviewer_type') == 'project_owner_self_review' and d.get('review_method') == dashboard.VERSION,
                'Missing explicit dashboard source-check confirmation.')
        require(d['candidate_sha256'] == r['candidate_sha256'] and all(d[k] == m[k] for k in ('source_sha256','ticker','evidence_type')),
                'Decision provenance mismatch.')
        narrative = m['evidence_type'] == 'narrative'
        mode = 'attributed_company_commentary_only' if narrative else 'exact_as_reported_lookup_only'
        require(m['allowed_mode'] == mode, 'Unexpected retrieval mode.')
        if narrative:
            text = c.get('source_record',{}).get('text') or c.get('text')
            require(isinstance(text,str) and bool(text.strip()), 'Narrative passage missing.')
        else:
            require(isinstance(c.get('value'),str) and bool(c['value'].strip()), 'Financial value missing.')
        entries.append({**m, 'candidate_sha256':r['candidate_sha256'],
                        'decision_sha256':prep.canonical_hash(d), 'review_decision':d['decision'],
                        'review_method':dashboard.VERSION, 'reviewer_type':'project_owner_self_review',
                        'approved_for_local_retrieval':True, 'verified_fact':False})
    manifest = {'version':VERSION, 'packet_sha256':digest, 'review_state_sha256':prep.canonical_hash(state),
                'dashboard_summary_sha256':prep.canonical_hash(saved_summary), 'queue_sha256':prep.QUEUE_DIGEST,
                'eligible_candidate_file_sha256':ELIGIBLE_DIGEST,'held_candidate_file_sha256':HELD_DIGEST,
                'legacy_cli_run_excluded':True, 'approval_scope':'pilot_only_local_retrieval',
                'independent_human_review':False, 'verified_facts':0, 'entries':entries}
    summary = {'version':'mvp-bounded-local-approval-summary-v1','candidates':296,
               'approved_for_local_retrieval':len(entries),'unreviewed_eligible_excluded':236,'held_excluded':45,
               'by_type':dict(collections.Counter(e['evidence_type'] for e in entries)),
               'by_company':dict(collections.Counter(e['ticker'] for e in entries)),
               'approved_for_ingestion':0,'verified_facts':0,'calculation_allowed':0,
               'cross_period_calculation_allowed':0,'cross_company_comparison_allowed':0,
               'cloud_ingestion_allowed':False,'independent_human_review':False,'network_calls':0,
               'legacy_cli_run_excluded':True,'source_files_hash_checked':75,
               'packet_sha256':digest,'manifest_sha256':prep.canonical_hash(manifest)}
    return manifest, summary


def build(root):
    out = root / OUTPUT
    review = root / dashboard.OUTPUT
    require(review.is_dir(), 'Dashboard review directory missing.')
    with (review/'.review.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        require(not out.exists(), 'Approval output already exists; preserve the existing run.')
        source = root / prep.PROPOSAL
        require(prep.file_hash(source/'eligible_candidates.json') == ELIGIBLE_DIGEST, 'Eligible candidate file differs from reviewed snapshot.')
        require(prep.file_hash(source/'held_candidates.json') == HELD_DIGEST, 'Held candidate file differs from reviewed snapshot.')
        packet = pilot.load_packet(root)  # checks the queue, reconstructs the packet, hashes all 75 original files
        state = dashboard.read_state(root,packet)
        saved = prep.read_json(review/'summary.json')
        manifest, summary = construct(packet,state,saved)
        temp = Path(tempfile.mkdtemp(prefix='.bounded-',dir=out.parent))
        try:
            dashboard.atomic_json(temp/'approval_manifest.json',manifest)
            dashboard.atomic_json(temp/'summary.json',summary)
            temp.rename(out)
        finally:
            if temp.exists(): shutil.rmtree(temp)
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local-use-confirmed',action='store_true')
    p.add_argument('--approve-reviewed-pilot-for-local-retrieval',action='store_true',
                   help='Confirm the dashboard decisions reflect actual source checks, not a functional test, and authorize only these records for local retrieval.')
    a = p.parse_args()
    if not (a.local_use_confirmed and a.approve_reviewed_pilot_for_local_retrieval):
        p.error('Both local-use and explicit pilot approval confirmations are required.')
    try:
        print(json.dumps(build(Path.cwd().resolve()),indent=2))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        p.exit(1,f'STOP: {exc}\n')


if __name__ == '__main__':
    main()
