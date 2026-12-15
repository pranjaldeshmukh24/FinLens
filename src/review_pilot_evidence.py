"""Collect explicit local pilot review decisions; never enables retrieval."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
try:
    from . import prepare_local_approval_review as prep
except ImportError:
    import prepare_local_approval_review as prep


def expected_packet(queue, candidates):
    sample = {}
    for key, meta in queue.items():
        if key in candidates:
            sample.setdefault((meta['ticker'], meta['evidence_type']), key)
    return [{'metadata': queue[k], 'candidate': candidates[k],
             'candidate_sha256': prep.canonical_hash(candidates[k]),
             'decision': 'pending'} for k in sample.values()]


def validate_packet(packet, queue, candidates):
    prep.require(packet == expected_packet(queue, candidates), 'Pilot packet changed or does not match the proposal.')
    prep.require(len(packet) == 15, 'Expected exactly 15 pilot records.')
    return packet


def load_packet(root):
    source = root / prep.PROPOSAL
    out = root / prep.OUTPUT
    queue = prep.read_json(source / 'review_queue.json')
    idx = prep.validate_queue(queue, prep.read_json(source / 'summary.json'))
    summary = prep.read_json(out / 'summary.json')
    prep.require(summary['version'] == 'mvp-local-approval-review-v1', 'Unexpected review summary version.')
    prep.require(summary['queue_sha256'] == prep.canonical_hash(queue), 'Review queue digest mismatch.')
    eligible_file = source / 'eligible_candidates.json'
    held_file = source / 'held_candidates.json'
    prep.require(prep.file_hash(eligible_file) == summary['eligible_candidate_file_sha256'], 'Eligible file changed.')
    prep.require(prep.file_hash(held_file) == summary['held_candidate_file_sha256'], 'Held file changed.')
    candidates = prep.bind_candidates(idx, prep.read_json(eligible_file))
    prep.verify_sources(root, queue)
    return validate_packet(prep.read_json(out / 'pilot_review_packet.json'), idx, candidates)


def make_decision(row, choice, note=''):
    mapping = {'p': 'source_match_reported', 'h': 'held_by_reviewer', 's': 'skipped'}
    prep.require(choice in mapping, 'Invalid decision.')
    prep.require(choice != 'h' or bool(note.strip()), 'Hold requires a reason.')
    m = row['metadata']
    return {'evidence_id': m['evidence_id'], 'candidate_sha256': row['candidate_sha256'],
            'source_sha256': m['source_sha256'], 'ticker': m['ticker'],
            'evidence_type': m['evidence_type'], 'decision': mapping[choice],
            'reviewer_note': note, 'reviewer_type': 'project_owner_self_review',
            'reviewed_at_utc': datetime.now(timezone.utc).isoformat(),
            **{k: False for k in prep.FLAGS}}


def summarize(decisions):
    return {'version': 'mvp-pilot-review-results-v1', 'pilot_records': len(decisions),
            'source_match_reported': sum(r['decision'] == 'source_match_reported' for r in decisions),
            'held_by_reviewer': sum(r['decision'] == 'held_by_reviewer' for r in decisions),
            'skipped': sum(r['decision'] == 'skipped' for r in decisions),
            'approved_for_local_retrieval': 0, 'approved_for_ingestion': 0,
            'verified_facts': 0, 'calculation_allowed': 0,
            'cloud_ingestion_allowed': False, 'network_calls': 0}


def run(root):
    out = root / prep.OUTPUT / 'pilot_decisions_v1'
    prep.require(not out.exists(), f'Output exists: {out}. Preserve it; do not overwrite.')
    packet = load_packet(root)
    decisions = []
    for i, row in enumerate(packet, 1):
        m = row['metadata']
        print('\n' + '=' * 70)
        print(f"{i}/15 | {m['ticker']} | {m['evidence_type']}")
        print('Original file:', root / m['source_path'])
        print('Locator:', json.dumps(m['locator'], ensure_ascii=False))
        print('Candidate (local only):')
        print(json.dumps(row['candidate'], ensure_ascii=False, indent=2))
        print('Check the original PDF page or spreadsheet cells; do not infer missing data.')
        if m['evidence_type'] == 'narrative':
            print('Check exact passage, source context, company, year and basis. If the passage is absent or unreadable, skip or hold.')
        else:
            print('Check exact metric label, value, unit, period/duration, basis and reporting scope/version.')
        while True:
            choice = input('[p] source matches / [h] hold / [s] skip: ').strip().lower()
            if choice not in ('p', 'h', 's'):
                continue
            note = input('Reason (required for hold; optional otherwise): ').strip() if choice != 's' else ''
            if choice == 'h' and not note:
                print('Please enter a reason.')
                continue
            decisions.append(make_decision(row, choice, note))
            break
    result = summarize(decisions)
    out.mkdir(parents=True, exist_ok=False)
    prep.write_json(out / 'decisions.json', decisions)
    prep.write_json(out / 'summary.json', result)
    print(json.dumps(result, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local-use-confirmed', action='store_true')
    args = p.parse_args()
    if not args.local_use_confirmed:
        p.error('Local use confirmation is required.')
    try:
        run(Path.cwd().resolve())
    except (ValueError, KeyError, TypeError, OSError, EOFError, KeyboardInterrupt) as exc:
        p.exit(1, f' STOP: {exc}\n')

if __name__ == '__main__':
    main()
