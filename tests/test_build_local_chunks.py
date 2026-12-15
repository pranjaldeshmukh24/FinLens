import copy
import hashlib
import pytest
from src import build_local_chunks as m

@pytest.fixture
def approved(monkeypatch):
    packet = []
    decisions = []
    for i,(ticker,typ) in enumerate((c,t) for c in sorted(m.approval.COMPANIES) for t in sorted(m.approval.TYPES)):
        narrative = typ == 'narrative'
        meta = {'evidence_id':f'{i+1:064x}', 'ticker':ticker,'evidence_type':typ,
                'slot_id':f'{ticker}-fixture-{typ}', 'source_sha256':'f'*64,'source_path':'data/raw/fixture.pdf',
                'locator':{'format':'pdf','pdf_page':1},'basis':'company_commentary' if narrative else 'consolidated',
                'review_status':m.prep.ELIGIBLE,'hold_reasons':[],
                'allowed_mode':'attributed_company_commentary_only' if narrative else 'exact_as_reported_lookup_only',
                **{k:False for k in m.prep.FLAGS}}
        if narrative:
            text = 'Synthetic commentary.  Keep exact whitespace.'
            meta.update(financial_year='2023-24',topic='Fixture',category='business_overview')
            source = {'text':text,'characters':len(text),'passage_sha256':hashlib.sha256(text.encode()).hexdigest(),'method':'pdfplumber_crop','bbox':[0,0,10,10]}
            cand = {**meta,'source_record':source}
        else:
            meta.update(metric='total_assets' if typ=='annual' else 'profit_for_period',literal_metric='total_assets' if typ=='annual' else 'profit_for_period',period_end='2024-03-31',duration_months=0 if typ=='annual' else 3,period_kind='point_in_time' if typ=='annual' else 'duration',unit='INR crore',operations_scope='as_reported_unspecified',reporting_version='original_filing')
            cand = {**meta,'value':'123.40','source_record':{'source_label':'Synthetic row','original_value':'1234.0','original_unit':'INR million'}}
        row = {'metadata':meta,'candidate':cand,'candidate_sha256':m.prep.canonical_hash(cand),'decision':'pending'}
        packet.append(row)
        d = m.approval.pilot.make_decision(row,'p','synthetic test')
        d.update(review_method=m.dashboard.VERSION,source_checked_confirmation=True)
        decisions.append(d)
    digest = m.prep.canonical_hash(packet)
    monkeypatch.setattr(m.approval,'PACKET_DIGEST',digest)
    state = {'version':m.dashboard.VERSION,'packet_sha256':digest,'decisions':decisions}
    review_summary = m.dashboard.summary(state,15)
    manifest, summary = m.approval.construct(packet,state,review_summary)
    monkeypatch.setattr(m,'MANIFEST_DIGEST',m.prep.canonical_hash(manifest))
    return packet,state,review_summary,manifest,summary


def test_exact_snapshot(approved):
    assert m.validate_snapshot(*approved) == approved[3]


def test_chunk_distribution(approved):
    chunks,s = m.make_chunks(approved[0],approved[3])
    assert len(chunks)==15 and s['by_kind']=={'structured_financial_record':10,'narrative_passage':5}
    assert set(c['evidence_id'] for c in chunks)==set(e['evidence_id'] for e in approved[3]['entries'])
    assert s['chunks_sha256']==m.prep.canonical_hash(chunks)
    assert s['embeddings_generated']==s['vector_records_written']==0


def test_financial_exact_value_and_provenance(approved):
    chunks,_=m.make_chunks(approved[0],approved[3])
    for c in chunks:
        if c['chunk_kind']=='structured_financial_record':
            assert c['value']=='123.40' and c['original_value']=='1234.0' and c['original_unit']=='INR million'
            assert c['lookup_key']['metric']==c['metric'] and c['retrieval_lane']=='exact_financial_lookup'
            assert c['locator']['pdf_page']==1
            assert c['duration_months']==(0 if c['evidence_type']=='annual' else 3)


def test_narrative_preserves_exact_text(approved):
    chunks,_=m.make_chunks(approved[0],approved[3])
    for c in chunks:
        if c['chunk_kind']=='narrative_passage':
            assert c['text']=='Synthetic commentary.  Keep exact whitespace.'
            assert c['text_sha256']==c['passage_sha256']
            assert c['allowed_mode']=='attributed_company_commentary_only'
            assert 'value' not in c and c['retrieval_lane']=='semantic_commentary'


def test_restricted_flags(approved):
    chunks,s=m.make_chunks(approved[0],approved[3])
    for c in chunks:
        assert c['approved_for_local_retrieval'] is True and c['verified_fact'] is False
        assert all(c[k] is False for k in m.prep.FLAGS if k!='approved_for_local_retrieval')
        body={k:v for k,v in c.items() if k!='chunk_id'}
        assert c['chunk_id']==m.prep.canonical_hash(body)
    assert s['unreviewed_excluded']==236 and s['held_excluded']==45
    assert s['network_calls']==0


def test_deterministic(approved):
    assert m.make_chunks(approved[0],approved[3])==m.make_chunks(approved[0],approved[3])


def test_changed_manifest(approved):
    p,s,r,a,b=copy.deepcopy(approved)
    a['entries'][0]['calculation_allowed']=True
    with pytest.raises(ValueError,match='manifest'): m.validate_snapshot(p,s,r,a,b)


def test_changed_summary(approved):
    p,s,r,a,b=copy.deepcopy(approved)
    b['approved_for_local_retrieval']=16
    with pytest.raises(ValueError,match='summary'): m.validate_snapshot(p,s,r,a,b)


def test_changed_packet(approved):
    p=copy.deepcopy(approved[0]); p[0]['candidate']['value']='999'
    with pytest.raises(ValueError,match='packet digest'): m.make_chunks(p,approved[3])


def test_build_and_no_overwrite(tmp_path,approved,monkeypatch):
    p,s,r,a,b=approved
    review=tmp_path/m.dashboard.OUTPUT; review.mkdir(parents=True)
    m.dashboard.atomic_json(review/'review_state.json',s); m.dashboard.atomic_json(review/'summary.json',r)
    approval=tmp_path/m.approval.OUTPUT; approval.mkdir()
    source=tmp_path/m.prep.PROPOSAL; source.mkdir(parents=True)
    for name,const in [('eligible_candidates.json','ELIGIBLE_DIGEST'),('held_candidates.json','HELD_DIGEST')]:
        f=source/name; f.write_text(name); monkeypatch.setattr(m.approval,const,m.prep.file_hash(f))
    a,b=m.approval.construct(p,s,r)
    monkeypatch.setattr(m,'MANIFEST_DIGEST',m.prep.canonical_hash(a))
    m.dashboard.atomic_json(approval/'approval_manifest.json',a); m.dashboard.atomic_json(approval/'summary.json',b)
    monkeypatch.setattr(m.approval.pilot,'load_packet',lambda root:p)
    result=m.build(tmp_path)
    assert result==m.prep.read_json(tmp_path/m.OUTPUT/'summary.json')
    assert len(m.prep.read_json(tmp_path/m.OUTPUT/'chunks.json'))==15
    with pytest.raises(ValueError,match='already exists'): m.build(tmp_path)
