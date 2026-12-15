import pytest
from src import review_pilot_evidence as m


def row():
    return {'metadata': {'evidence_id':'a'*64, 'source_sha256':'b'*64, 'ticker':'DEMO', 'evidence_type':'annual'}, 'candidate_sha256':'c'*64}


def test_match_does_not_approve():
    d = m.make_decision(row(), 'p')
    assert d['decision'] == 'source_match_reported'
    assert all(d[k] is False for k in m.prep.FLAGS)


def test_hold_requires_reason():
    with pytest.raises(ValueError):
        m.make_decision(row(), 'h')


def test_skip_is_not_match():
    assert m.make_decision(row(), 's')['decision'] == 'skipped'


def test_summary_never_approves():
    s = m.summarize([m.make_decision(row(), 'p'), m.make_decision(row(), 'h', 'unit differs'), m.make_decision(row(), 's')])
    assert s['source_match_reported'] == s['held_by_reviewer'] == s['skipped'] == 1
    assert s['approved_for_local_retrieval'] == s['verified_facts'] == 0


def test_packet_tamper_rejected():
    with pytest.raises(ValueError, match='changed'):
        m.validate_packet([row()], {}, {})
