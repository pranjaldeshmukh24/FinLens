import copy
import pytest
from src import prepare_local_approval_review as m


def row(status=m.ELIGIBLE):
    return {'evidence_id':'a'*64, 'review_status':status, 'ticker':'DEMO', **{k:False for k in m.FLAGS}}


def test_canonical_hash_stable():
    assert m.canonical_hash({'a':1,'b':2}) == m.canonical_hash({'b':2,'a':1})


def test_duplicate_ids_rejected():
    with pytest.raises(ValueError,match='Duplicate'):
        m.index_records([row(),row()])


def test_held_rejected_from_eligible_file():
    r=row(m.HELD)
    with pytest.raises(ValueError,match='IDs'):
        m.bind_candidates({r['evidence_id']:r},[r])


def test_candidate_metadata_mismatch_rejected():
    r=row(); c=copy.deepcopy(r); c['ticker']='OTHER'
    with pytest.raises(ValueError,match='metadata mismatch'):
        m.bind_candidates({r['evidence_id']:r},[c])


def test_enabled_permission_rejected():
    r=row(); c=copy.deepcopy(r); c['calculation_allowed']=True
    with pytest.raises(ValueError):
        m.bind_candidates({r['evidence_id']:r},[c])


def test_wrapped_candidates():
    r=row(); assert m.candidate_rows({'version':'demo','records':[r]}) == [r]


def test_ambiguous_shape_rejected():
    with pytest.raises(ValueError,match='structure'):
        m.candidate_rows({'first':[row()],'second':[row()]})


def test_profile_does_not_expose_values():
    r=row(); r['value']=12345
    assert m.profile({r['evidence_id']:r})['unspecified']['value']=={'int':1}
    assert '12345' not in str(m.profile({r['evidence_id']:r}))


def test_valid_candidate_binding():
    r=row(); c={**r,'value':42}
    assert m.bind_candidates({r['evidence_id']:r},[c]) == {r['evidence_id']:c}
