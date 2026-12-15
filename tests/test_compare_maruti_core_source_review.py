import copy
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from compare_maruti_core_source_review import compare
from build_candidate_register import load

@pytest.fixture
def inputs():
    ref=load(Path(__file__).resolve().parents[1]/'data/processed/extraction/core_validation_v1/maruti_source_reference_v1.json')['readings']
    q=[dict(r,operations_scope_hint=r['operations_scope'],review_flags=['pending']) for r in ref]
    e=[dict(review_id=r['review_id'],observation_id=r['observation_id'],source_sha256=r['source_sha256'],candidate_value=r['source_value'],normalized_value=r['source_value'],unit_candidate='INR crore') for r in ref]
    o=[dict(observation_id=r['observation_id'],source_sha256=r['source_sha256'],source={'source_unit':r['original_unit'],'raw_value':r['original_value']}) for r in ref]
    return q,e,ref,o

def test_match(inputs):
    assert all(r['status']=='exact_numeric_unit_match' and not r['approved_for_ingestion'] for r in compare(*inputs))
def test_numeric_mismatch(inputs):
    inputs[1][0].update(candidate_value='1',normalized_value='1')
    assert compare(*inputs)[0]['status']=='numeric_mismatch'
def test_unit_mismatch(inputs):
    inputs[1][0]['unit_candidate']='INR lakh'
    assert compare(*inputs)[0]['status']=='unit_mismatch'
def test_raw_value_mismatch(inputs):
    inputs[3][0]['source']['raw_value']='1'
    assert compare(*inputs)[0]['status']=='numeric_mismatch'
def test_bad_normalization(inputs):
    inputs[2][0]['source_value']='1'
    with pytest.raises(ValueError,match='source normalization'):compare(*inputs)
def test_source_identity_mismatch(inputs):
    inputs[2][0]['source_sha256']='bad'
    with pytest.raises(ValueError,match='Reference mismatch'):compare(*inputs)
def test_bad_header(inputs):
    inputs[2][0]['header_evidence']['unit_header']='₹ in crore'
    with pytest.raises(ValueError,match='header mismatch'):compare(*inputs)
def test_missing_reference(inputs):
    inputs[2].pop()
    with pytest.raises(ValueError,match='coverage mismatch'):compare(*inputs)
