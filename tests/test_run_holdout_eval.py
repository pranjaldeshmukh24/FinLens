import copy
from contextlib import closing
import pytest
from src import run_holdout_eval as m
from test_run_offline_eval import pilot


def fixture_cases(pilot):
    chunks,_=pilot
    return [c for c in m.gold.make_cases(chunks) if c['split']=='holdout']


def test_select_cases(pilot):
    cases=m.gold.make_cases(pilot[0]); config={'development_case_ids':[c['case_id'] for c in cases if c['split']=='development'],'holdout_case_ids':[c['case_id'] for c in cases if c['split']=='holdout'],'top_k':3}
    assert m.select_cases(cases,config)==fixture_cases(pilot)
    config['holdout_case_ids'].reverse()
    with pytest.raises(ValueError,match='case IDs'): m.select_cases(cases,config)


def test_top_k_frozen(pilot):
    cases=m.gold.make_cases(pilot[0]); config={'development_case_ids':[c['case_id'] for c in cases if c['split']=='development'],'holdout_case_ids':[c['case_id'] for c in cases if c['split']=='holdout'],'top_k':2}
    with pytest.raises(ValueError,match='top-k'): m.select_cases(cases,config)


def test_development_refused(pilot):
    c=next(c for c in m.gold.make_cases(pilot[0]) if c['split']=='development')
    with pytest.raises(ValueError,match='reserved holdout'): m.run_cases([c],None,None)


def test_frozen_hash_tamper(tmp_path):
    with pytest.raises(ValueError,match='configuration hash'): m.verify_frozen(tmp_path,{}, {'freeze_sha256':m.FREEZE_DIGEST})


def test_frozen_code_tamper(tmp_path,monkeypatch):
    lineage=dict(dataset_sha256=m.dev.DATASET_DIGEST,database_sha256=m.gold.DB_DIGEST,model_metadata_sha256=m.ret.MODEL_DIGEST,calibration_sha256=m.freeze.CALIBRATION_DIGEST,development_results_sha256=m.freeze.RESULTS_DIGEST)
    config=dict(**lineage,version='mvp-offline-eval-freeze-v1',similarity_threshold=m.freeze.THRESHOLD,top_k=3,threshold_rule='top_score is not None and top_score >= similarity_threshold',owner_review_attestation=True,independent_gold_labels=0,holdout_executed=False,production_validated=False,code_file_sha256={},approved_for_local_retrieval=15,approved_for_ingestion=0,verified_facts=0,calculation_allowed=0,network_calls=0,cloud_ingestion_allowed=False)
    for name in m.freeze.CODE_FILES:
        p=tmp_path/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(name); config['code_file_sha256'][name]=m.prep.file_hash(p)
    digest=m.prep.canonical_hash(config); monkeypatch.setattr(m,'FREEZE_DIGEST',digest)
    summary=dict(**lineage,version='mvp-offline-eval-freeze-summary-v1',freeze_sha256=digest,frozen_threshold=m.freeze.THRESHOLD,owner_review_attested_labels=50,independent_gold_labels=0,holdout_cases_executed=0,retrieval_queries_executed=0,draft_dataset_modified=False)
    m.verify_frozen(tmp_path,config,summary)
    (tmp_path/m.freeze.CODE_FILES[0]).write_text('tampered')
    with pytest.raises(ValueError,match='code hash mismatch'): m.verify_frozen(tmp_path,config,summary)


def test_no_overwrite(tmp_path):
    (tmp_path/m.OUTPUT).mkdir(parents=True)
    with pytest.raises(ValueError,match='already exists'): m.build(tmp_path)


def run_fixture(tmp_path,pilot,encode):
    chunks,vectors=pilot; path=tmp_path/'db'; m.ret.write_db(path,chunks,vectors)
    with closing(m.ret.read_db(path)) as db: return m.run_cases(fixture_cases(pilot),db,encode)


def test_full_holdout_fixture(tmp_path,pilot,monkeypatch):
    def forbidden(*args): raise AssertionError('Do not calibrate holdout')
    monkeypatch.setattr(m.dev,'calibrate',forbidden)
    rows=run_fixture(tmp_path,pilot,lambda text: [0.,1.]+[0.]*382 if 'compensation' in text else [1.]+[0.]*383)
    metrics,gate,lat,failures=m.summarize(rows,m.freeze.THRESHOLD)
    assert metrics['financial_passed']==8 and metrics['wrong_year_empty']==2 and metrics['off_topic_raw_candidate_returned']==2
    assert metrics['raw_recall_at_1']==1 and metrics['raw_precision_at_3_fixed_denominator']==1/3
    assert gate['relevant_accepted']==4 and gate['negative_rejected']==4 and failures==[]
    assert sum(r['status']=='not_evaluated' for r in rows)==4 and set(lat)=={'financial','narrative'}


def test_false_acceptance_preserved(tmp_path,pilot):
    rows=run_fixture(tmp_path,pilot,lambda _: [1.]+[0.]*383)
    _,gate,_,failures=m.summarize(rows,m.freeze.THRESHOLD)
    assert gate['negative_accepted']==2 and failures==['HINDUNILVR-08','RELIANCE-08']


def test_false_rejection_preserved(tmp_path,pilot):
    rows=run_fixture(tmp_path,pilot,lambda _: [0.,1.]+[0.]*382)
    _,gate,_,failures=m.summarize(rows,m.freeze.THRESHOLD)
    assert gate['relevant_accepted']==0 and len(failures)==4


def test_changed_threshold_refused():
    with pytest.raises(ValueError,match='Frozen threshold'): m.summarize([],.7)
