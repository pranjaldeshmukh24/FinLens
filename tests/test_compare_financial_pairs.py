import copy
import pytest
from src import compare_financial_pairs as m
from test_prepare_comparison_review import fixture

@pytest.fixture
def packet(fixture,tmp_path,monkeypatch):
    q,c,ch=fixture
    values=['146449','1755986','240893','255324','914472','980136']
    for row,value in zip(q,values):
        candidate=c[row['evidence_id']];candidate['value']=value;row['source_sha256']='a'*64;candidate['source_sha256']='a'*64
        for chunk in ch:
            if chunk['evidence_id']==row['evidence_id']:
                chunk.update(value=value,source_sha256='a'*64,candidate_sha256=m.prep.canonical_hash(candidate))
    p=m.review.select(q,c,ch);digest=m.prep.canonical_hash(p)
    monkeypatch.setattr(m.review,'load',lambda root:p);monkeypatch.setattr(m,'PACKET',digest)
    out=tmp_path/m.review.OUT;out.mkdir(parents=True);m.prep.write_json(out/'packet.json',p)
    for k in m.OPERATIONS:
        d={**m.review.decision(k,'pass','Synthetic test review only.'),'packet_sha256':digest};m.prep.write_json(out/f'{k}_decision.json',d)
    return p,tmp_path

def test_authorization_and_checks(packet):
    p,root=packet
    with pytest.raises(ValueError):m.authorization(root)
    with pytest.raises(ValueError):m.authorization(root,True,'yes')
    _,a=m.authorization(root,True,m.ACK)
    assert m.authorization(root)==(p,a)
    s=m.check(p,a);assert s['passed']==s['cases']==10
    assert not a['general_retrieval_expanded'] and not p['permissions_granted']

@pytest.mark.parametrize('bad',['held','packet','changed_note','grant'])
def test_integrity(packet,bad):
    p,root=packet;m.authorization(root,True,m.ACK)
    path=root/m.review.OUT/'P1_decision.json'
    if bad=='packet':path=root/m.review.OUT/'packet.json'
    if bad=='grant':path=root/m.OUT/'authorization.json'
    d=m.prep.read_json(path)
    if bad=='held':d['verdict']='held_by_owner'
    elif bad=='packet':d['production_validated']=True
    elif bad=='changed_note':d['note']='Changed after authorization.'
    else:d['cloud_allowed']=True
    m.prep.write_json(path,d)
    with pytest.raises(ValueError):m.authorization(root)

@pytest.mark.parametrize('pair,op,value',[('P1','absolute_difference','1609537'),('P2','absolute_difference','724812'),('P3','reported_yoy_growth','5.99'),('P4','reported_yoy_growth','7.18')])
def test_results(packet,pair,op,value):
    p,root=packet;_,a=m.authorization(root,True,m.ACK);r=m.calculate(p,a,pair,op)
    assert r['value']==value and len(r['operands'])==2 and all(o['source']['locator']['pdf_page']==1 for o in r['operands'])

def test_zero_base(packet):
    p,root=packet;p=copy.deepcopy(p);p['records']['R1']['value']='0';a=m.grant(p,{})
    with pytest.raises(ValueError):m.calculate(p,a,'P3','reported_yoy_growth')
