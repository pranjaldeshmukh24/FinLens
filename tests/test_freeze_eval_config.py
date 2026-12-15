import copy
import pytest
from src import freeze_eval_config as m


def test_attestation_required(tmp_path):
    with pytest.raises(ValueError,match='Owner review'): m.build(tmp_path)


def test_no_overwrite(tmp_path):
    (tmp_path/m.OUTPUT).mkdir(parents=True)
    with pytest.raises(ValueError,match='already exists'): m.build(tmp_path,True)


def test_result_tampering():
    with pytest.raises(ValueError,match='result hash'): m.verify_development([],{}, {'results_sha256':m.RESULTS_DIGEST},[])


def test_calibration_tampering(monkeypatch):
    monkeypatch.setattr(m,'RESULTS_DIGEST',m.prep.canonical_hash([]))
    with pytest.raises(ValueError,match='Calibration hash'): m.verify_development([],{}, {'results_sha256':m.RESULTS_DIGEST,'calibration_sha256':m.CALIBRATION_DIGEST},[])


def test_threshold_full_precision():
    assert m.THRESHOLD == .5669185113849664
    assert m.dev.gate({'top_score':m.THRESHOLD},m.THRESHOLD)
    assert not m.dev.gate({'top_score':None},m.THRESHOLD)


def test_review_document_tampering(tmp_path):
    folder=tmp_path/m.gold.OUTPUT; folder.mkdir(parents=True)
    cases=[{'label_review_status':'pending_owner_review'}]*50
    m.ret.emb.dashboard.atomic_json(folder/'eval_cases.json',cases)
    # stub rendering to isolate the document equality check
    from unittest.mock import patch
    with patch.object(m.gold,'review_text',return_value='expected'):
        (folder/'review_labels.md').write_text('altered')
        with pytest.raises(ValueError,match='Review document'): m.verify_review_material(tmp_path,[])


def test_hdfc_second_claim(tmp_path,monkeypatch):
    folder=tmp_path/m.gold.OUTPUT; folder.mkdir(parents=True)
    cases=[{'label_review_status':'pending_owner_review'}]*50
    m.ret.emb.dashboard.atomic_json(folder/'eval_cases.json',cases)
    monkeypatch.setattr(m.gold,'review_text',lambda c:'expected')
    (folder/'review_labels.md').write_text('expected')
    c={'ticker':'HDFCBANK','evidence_type':'narrative','text':'net interest earnings'}
    with pytest.raises(ValueError,match='second claim'): m.verify_review_material(tmp_path,[c])
    c['text']+=' and gains or losses on investment operations'
    assert m.verify_review_material(tmp_path,[c])==cases


def test_reproduce_frozen_development(monkeypatch):
    rows=[]
    for i in range(12):
        rows.append(dict(case_id='f'+str(i),category='financial_answerable' if i<6 else 'financial_unavailable',lane='financial',expected_outcome='answer_as_reported' if i<6 else 'insufficient_evidence',expected_chunk_ids=['x'] if i<6 else [],passed=True,latency_ms=1.0))
        positive=i<6
        r=dict(case_id='n'+str(i),category='narrative_answerable' if positive else ('narrative_wrong_year' if i<9 else 'narrative_off_topic'),lane='narrative',expected_outcome='answer_with_attribution' if positive else 'insufficient_evidence',expected_chunk_ids=['x'] if positive else [],returned_chunk_ids=['x'] if positive or i>=9 else [],top_score=m.THRESHOLD if positive else (.4 if i>=9 else None),top_is_relevant=positive,latency_ms=10.0)
        if positive:
            r.update(ranking_at_1=m.dev.ranking(['x'],['x'],1),ranking_at_3=m.dev.ranking(['x'],['x'],3))
        rows.append(r)
    for i in range(6):
        rows.append(dict(case_id='d'+str(i),category='clarification' if i<3 else 'policy_restricted',lane='clarification' if i<3 else 'policy',expected_outcome='clarify' if i<3 else 'restricted',expected_chunk_ids=[]))
    metrics,config,latency=m.dev.summarize(rows)
    lineage=dict(dataset_sha256=m.dev.DATASET_DIGEST,database_sha256=m.gold.DB_DIGEST,model_metadata_sha256=m.ret.MODEL_DIGEST)
    config.update(**lineage,split='development',label_review_status='pending_owner_review')
    rh,ch=m.prep.canonical_hash(rows),m.prep.canonical_hash(config)
    monkeypatch.setattr(m,'RESULTS_DIGEST',rh); monkeypatch.setattr(m,'CALIBRATION_DIGEST',ch)
    summary=dict(**lineage,results_sha256=rh,calibration_sha256=ch,version='mvp-offline-retrieval-development-v1',development_cases=30,retrieval_cases_executed=24,holdout_cases_executed=0,labels_pending_owner_review=50,independent_gold_labels=0,threshold_production_validated=False,metrics=metrics,latency=latency,development_gate_metrics=config['development_metrics'],provisional_threshold=m.THRESHOLD)
    m.verify_development(rows,config,summary,rows)
    summary['provisional_threshold']=.57
    with pytest.raises(ValueError,match='threshold'): m.verify_development(rows,config,summary,rows)
