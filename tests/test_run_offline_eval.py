import copy
import math
from contextlib import closing
import pytest
from src import run_offline_eval as m


def row(score,positive=True,relevant=True):
    return {'top_score':score,'expected_outcome':'answer_with_attribution' if positive else 'insufficient_evidence','top_is_relevant':relevant if positive else False}


def test_ranking():
    assert m.ranking(['bad','a'],['a'],3)=={'recall':1.,'precision':1/3,'reciprocal_rank':.5}


def test_ranking_empty():
    assert m.ranking([],['a'],1)=={'recall':0.,'precision':0.,'reciprocal_rank':0.}


def test_gate_no_candidate():
    assert not m.gate(row(None,False),-1)


def test_gate_boundary():
    assert m.gate(row(.5),.5)


def test_calibration_separated():
    cfg=m.calibrate([row(.8),row(.7),row(.4,False),row(None,False)])
    assert cfg['provisional_threshold']==.7 and cfg['development_metrics']['candidate_gate_accuracy']==1


def test_calibration_overlap():
    cfg=m.calibrate([row(.4),row(.8,False)])
    assert cfg['provisional_threshold']>.8 and cfg['development_metrics']['relevant_accepted']==0


def test_calibration_wrong_candidate():
    cfg=m.calibrate([row(.8,True,False),row(.9),row(.4,False)])
    assert cfg['provisional_threshold']==.9


def test_percentile():
    assert m.percentile([0,10],.95)==9.5


def test_holdout_refused():
    with pytest.raises(ValueError,match='Holdout'): m.run_cases([{'split':'holdout'}],None,None)


def test_nonretrieval_not_scored():
    c={'split':'development','case_id':'a','category':'policy_restricted','lane':'policy','expected_outcome':'restricted','retrieval_args':{},'expected_chunk_ids':[]}
    assert m.run_cases([c],None,None)[0]['status']=='not_evaluated'


@pytest.fixture
def pilot():
    chunks=[]; vectors=[]
    for t,(_,metric,date,val,assets,year,topic,n1,n2) in m.gold.SPECS.items():
        for k in ('quarterly','annual','narrative'):
            c={'ticker':t,'evidence_type':k,'chunk_id':t+k,'evidence_id':'e'+t+k,'source_path':'fixture.pdf','source_sha256':'f'*64,'locator':{'pdf_page':1},**{f:False for f in m.prep.FLAGS},'approved_for_local_retrieval':True,'verified_fact':False}
            if k=='narrative':
                c.update(financial_year=year,topic=topic,text=n1[1]+'. '+n2[1],basis='company_commentary',chunk_kind='narrative_passage')
                vectors.append({'chunk_id':c['chunk_id'],'vector':[1.]+[0.]*383})
            else: c.update(metric=metric if k=='quarterly' else 'total_assets',period_end=date if k=='quarterly' else '2024-03-31',duration_months=3 if k=='quarterly' else 0,basis='consolidated',unit='INR crore',value=val if k=='quarterly' else assets,operations_scope='as_reported_unspecified',reporting_version='fixture',chunk_kind='structured_financial_record')
            chunks.append(c)
    return chunks,vectors


def test_full_development_fixture(tmp_path,pilot):
    chunks,vectors=pilot; cases=[c for c in m.gold.make_cases(chunks) if c['split']=='development']
    path=tmp_path/'db'; m.ret.write_db(path,chunks,vectors)
    def encode(text): return [0.,1.]+[0.]*382 if 'compensation' in text else [1.]+[0.]*383
    with closing(m.ret.read_db(path)) as db: rows=m.run_cases(cases,db,encode)
    metrics,cfg,lat=m.summarize(rows)
    assert metrics['financial_passed']==12 and metrics['wrong_year_empty']==3 and metrics['off_topic_raw_candidate_returned']==3
    assert metrics['raw_recall_at_3']==1 and metrics['raw_precision_at_3_fixed_denominator']==1/3
    assert cfg['development_metrics']['relevant_accepted']==6 and cfg['development_metrics']['negative_accepted']==0
    assert sum(r['status']=='not_evaluated' for r in rows)==6
    assert set(lat)=={'financial','narrative'}


def test_dataset_tampering(tmp_path,pilot,monkeypatch):
    chunks,_=pilot; cases=m.gold.make_cases(chunks); folder=tmp_path/m.gold.OUTPUT; folder.mkdir(parents=True)
    digest=m.prep.canonical_hash(cases); monkeypatch.setattr(m,'DATASET_DIGEST',digest)
    summary={'dataset_sha256':digest,'version':m.gold.VERSION,'labels_pending_owner_review':50,'independent_gold_labels':0,'database_sha256':m.gold.DB_DIGEST,'chunks_sha256':m.ret.emb.CHUNKS_DIGEST}
    m.ret.emb.dashboard.atomic_json(folder/'summary.json',summary); m.ret.emb.dashboard.atomic_json(folder/'eval_cases.json',cases)
    assert len(m.load_cases(tmp_path,chunks))==30
    cases[0]['question']='changed'; m.ret.emb.dashboard.atomic_json(folder/'eval_cases.json',cases)
    with pytest.raises(ValueError,match='hash mismatch'): m.load_cases(tmp_path,chunks)
