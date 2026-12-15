import copy
import pytest
from src import build_bounded_approval_manifest as m

@pytest.fixture
def reviewed(monkeypatch):
    packet = []
    decisions = []
    for i,(ticker,typ) in enumerate((c,t) for c in sorted(m.COMPANIES) for t in sorted(m.TYPES)):
        meta = {'evidence_id':f'{i+1:064x}', 'ticker':ticker,'evidence_type':typ,
                'source_sha256':'f'*64,'source_path':'data/raw/fixture.pdf','review_status':m.prep.ELIGIBLE,
                'hold_reasons':[],'allowed_mode':'attributed_company_commentary_only' if typ=='narrative' else 'exact_as_reported_lookup_only',
                **{k:False for k in m.prep.FLAGS}}
        cand = {**meta, 'source_record':{'text':'Synthetic fixture'}} if typ=='narrative' else {**meta,'value':'123'}
        row = {'metadata':meta,'candidate':cand,'candidate_sha256':m.prep.canonical_hash(cand),'decision':'pending'}
        packet.append(row)
        d = m.pilot.make_decision(row,'p','synthetic test')
        d.update(review_method=m.dashboard.VERSION,source_checked_confirmation=True)
        decisions.append(d)
    digest=m.prep.canonical_hash(packet)
    monkeypatch.setattr(m,'PACKET_DIGEST',digest)
    state={'version':m.dashboard.VERSION,'packet_sha256':digest,'decisions':decisions}
    return packet,state,m.dashboard.summary(state,15)

def test_exact_bounded_permissions(reviewed):
    manifest,s=m.construct(*reviewed)
    assert len(manifest['entries'])==s['approved_for_local_retrieval']==15
    assert s['unreviewed_eligible_excluded']==236 and s['held_excluded']==45
    assert s['by_type']=={'annual':5,'quarterly':5,'narrative':5}
    for e in manifest['entries']:
        assert e['approved_for_local_retrieval'] is True
        assert all(e[k] is False for k in m.prep.FLAGS if k!='approved_for_local_retrieval')
        assert e['verified_fact'] is False
        assert 'source_record' not in e and 'value' not in e
    assert s['manifest_sha256']==m.prep.canonical_hash(manifest)

def test_changed_packet(reviewed):
    reviewed[0][0]['candidate']['value']='999'
    with pytest.raises(ValueError,match='snapshot'): m.construct(*reviewed)

def test_incomplete(reviewed):
    reviewed[1]['decisions'].pop()
    with pytest.raises(ValueError,match='Incomplete'): m.construct(*reviewed)

def test_duplicate(reviewed):
    reviewed[1]['decisions'][1]=copy.deepcopy(reviewed[1]['decisions'][0])
    with pytest.raises(ValueError,match='Duplicate'): m.construct(*reviewed)

def test_summary_mismatch(reviewed):
    reviewed[2]['source_match_reported']=14
    with pytest.raises(ValueError,match='summary'): m.construct(*reviewed)

@pytest.mark.parametrize('field,value',[('source_checked_confirmation',False),('review_method','legacy'),('reviewer_type','other')])
def test_confirmation_and_method(reviewed,field,value):
    reviewed[1]['decisions'][0][field]=value
    with pytest.raises(ValueError,match='confirmation'): m.construct(*reviewed)

def test_decision_hash_mismatch(reviewed):
    reviewed[1]['decisions'][0]['candidate_sha256']='d'*64
    with pytest.raises(ValueError,match='provenance'): m.construct(*reviewed)

def test_unexpected_permission(reviewed):
    reviewed[1]['decisions'][0]['calculation_allowed']=True
    with pytest.raises(ValueError,match='permission'): m.construct(*reviewed)

def test_hold_not_approved(reviewed):
    p,s,_=reviewed
    s['decisions'][0]['decision']='held_by_reviewer'
    with pytest.raises(ValueError,match='15-pass'): m.construct(p,s,m.dashboard.summary(s,15))

def test_missing_review_dir(tmp_path):
    with pytest.raises(ValueError,match='directory missing'): m.build(tmp_path)

def test_build_and_no_overwrite(tmp_path,reviewed,monkeypatch):
    packet,state,s=reviewed
    review=tmp_path/m.dashboard.OUTPUT
    review.mkdir(parents=True)
    m.dashboard.atomic_json(review/'review_state.json',state)
    m.dashboard.atomic_json(review/'summary.json',s)
    source=tmp_path/m.prep.PROPOSAL
    source.mkdir(parents=True)
    for name,const in [('eligible_candidates.json','ELIGIBLE_DIGEST'),('held_candidates.json','HELD_DIGEST')]:
        f=source/name; f.write_text(name); monkeypatch.setattr(m,const,m.prep.file_hash(f))
    monkeypatch.setattr(m.pilot,'load_packet',lambda root: packet)
    result=m.build(tmp_path)
    assert result['approved_for_local_retrieval']==15
    assert m.prep.read_json(tmp_path/m.OUTPUT/'summary.json')==result
    with pytest.raises(ValueError,match='already exists'): m.build(tmp_path)
