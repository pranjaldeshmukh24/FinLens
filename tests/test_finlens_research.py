import json
from contextlib import closing
import pytest
from src import finlens_research as m
from test_compare_financial_pairs import packet
from test_prepare_comparison_review import fixture

@pytest.mark.parametrize('q,pair,op',[(m.EXAMPLES[0],'P1','side_by_side'),(m.EXAMPLES[1],'P2','side_by_side'),(m.EXAMPLES[2],'P3','reported_yoy_growth'),(m.EXAMPLES[3],'P4','reported_yoy_growth'),('Compare Reliance Industries versus Tata Consultancy Services consolidated total assets for FY24?','P1','side_by_side'),('Calculate the absolute difference between TCS and Reliance consolidated revenue from operations for FY25?','P2','absolute_difference'),('Compare TCS and Reliance consolidated revenue from operations for FY25 in USD?','restricted',None),('Calculate TCS organic revenue growth from FY24 to FY25?','restricted',None),('Compare TCS and Reliance consolidated total assets for FY25?','restricted',None),('Compare TCS and Reliance and HUL consolidated total assets for FY24?','restricted',None),(m.conv.CHECKS[6][0],None,None)])
def test_plan(q,pair,op):assert m.plan(q)==(pair,op)

def test_context():
    assert m.plan(m.FOLLOW,'P1')==('P1','absolute_difference')
    assert m.plan(m.FOLLOW,'P2')==('P2','absolute_difference')
    assert m.plan(m.FOLLOW,'P3')==('clarify',None)
    assert m.plan(m.FOLLOW)==('clarify',None)


def test_app(packet):
    p,root=packet;_,a=m.calc.authorization(root,True,m.calc.ACK)
    def baseline(q):return {'status':'clarify','answer':'test baseline','sources':[],'generation_mode':'none'}
    def candidate(q):return ({'status':'clarify','answer':'hidden test candidate','sources':[],'generation_mode':'none'}, {})
    with closing(m.shadow.connect(root/m.DB,True)) as db:
        app=m.App(root,db,baseline,candidate,{},p,a)
        ask=lambda q,prior=None:app.ask({'question':q,'prior_id':prior})
        r=ask(m.EXAMPLES[0]);assert r['comparison']['pair_id']=='P1' and len(r['sources'])==2
        r2=ask(m.FOLLOW,r['event_id']);assert r2['comparison']['value']=='1609537'
        assert ask(m.FOLLOW)['status']=='clarify'
        s=ask('What is revenue in 2025 for TCS?');assert 'hidden test candidate' not in json.dumps(s)
        assert ask(m.FOLLOW,s['event_id'])['status']=='clarify'
        assert ask(m.EXAMPLES[2])['comparison']['value']=='5.99'
        assert m.report(db)['turns']==6
        app2=m.App(root,db,baseline,candidate,{},p,a)
        assert app2.ask({'question':m.FOLLOW,'prior_id':r['event_id']})['status']=='clarify'
        # Revocation/change must prevent further calculations, not silently use the cached packet.
        (root/m.calc.OUT/'authorization.json').unlink()
        with pytest.raises(ValueError):ask(m.EXAMPLES[0])


def test_assets():
    s=(m.ASSETS/'app.js').read_text();assert 'textContent' in s and 'innerHTML' not in s and 'prior=null' in s
    assert '<select' not in (m.ASSETS/'index.html').read_text()

def test_http(tmp_path):
    import http.client
    import threading
    class Stub:
        token='test-token'
        def ask(self,body):return {'received':body}
    with m.ui.LocalServer(('127.0.0.1',0),m.Handler) as s:
        s.app=Stub();t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
        port=s.server_port
        headers={'Origin':f'http://127.0.0.1:{port}','X-FinLens-Token':'test-token','Content-Type':'application/json'}
        def call(method,path,headers=None,body=None):
            c=http.client.HTTPConnection('127.0.0.1',port,timeout=3)
            try:
                c.request(method,path,body=body,headers=headers or {});r=c.getresponse();return r.status,r.read()
            finally:c.close()
        try:
            assert b'test-token' in call('GET','/')[1]
            assert call('GET','/app.js')[0]==200
            body=json.dumps({'question':m.FOLLOW,'prior_id':'a'*32})
            code,raw=call('POST','/api/ask',headers,body);assert code==200 and json.loads(raw)['received']['prior_id']=='a'*32
            assert call('POST','/api/ask',{**headers,'Origin':'https://example.org'},body)[0]==403
            assert call('POST','/api/ask',{**headers,'X-FinLens-Token':'bad'},body)[0]==403
            assert call('POST','/api/ask',headers,'{"question":"q","prior_id":"bad"}')[0]==400
            assert call('POST','/api/ask',headers,'{"question":"q","prior_id":null,"variant":"candidate"}')[0]==400
        finally:s.shutdown();t.join(3)
