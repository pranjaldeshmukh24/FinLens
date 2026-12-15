import json
from pathlib import Path
from collections import Counter
from compare_core_source_review_v2 import compare, key, VERSION
from test_compare_core_source_review import sample

BASE=Path(__file__).resolve().parents[1]/'data/processed/extraction/core_validation_v1'
def test_reference_expands_without_modifying_prior_readings():
    old=json.loads((BASE/'tcs_reliance_visual_reference_v1.json').read_text())
    new=json.loads((BASE/'tcs_reliance_visual_reference_v2.json').read_text())
    assert new['version']==VERSION
    assert new['readings'][:66]==old['readings']
    assert new['queue_sha256']==old['queue_sha256'] and new['gaps_sha256']==old['gaps_sha256']
    assert len({key(r) for r in new['readings']})==72
    assert Counter(r['ticker'] for r in new['readings'])=={'TCS':36,'RELIANCE':36}
    assert sum(r['review_id'] is None for r in new['readings'])==10

def test_v2_comparison_does_not_approve():
    a,b,r=sample()
    assert compare([a],[b],[],[r])[0]['status']=='numeric_match_unit_visually_corroborated'
    assert not compare([a],[b],[],[r])[0]['approved_for_ingestion']
    b['candidate_value']='13785'
    assert compare([a],[b],[],[r])[0]['status']=='numeric_mismatch'
