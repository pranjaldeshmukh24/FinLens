import json
from contextlib import closing
from http.client import HTTPConnection
from threading import Thread
import pytest
from src import finlens_ui as ui

@pytest.fixture
def app(tmp_path):
    with closing(ui.shadow.connect(tmp_path/'events.sqlite3',True)) as db:
        base=lambda q: {'status':'insufficient_evidence','generation_mode':'none','answer':'Baseline only','sources':[]}
        cand=lambda q: ({'status':'answer_with_attribution','generation_mode':'extractive_qa_candidate','answer':'PRIVATE CANDIDATE','sources':[]},{'private':'trace'})
        yield ui.App(tmp_path,db,base,cand,{'version':'fixture'})

def test_ask_logs_without_candidate(app):
    r=app.ask({'question':'Maruti total outlets?'})
    assert r['answer']=='Baseline only' and 'PRIVATE' not in json.dumps(r) and not r['release_authorized']
    event=ui.shadow.inspect(app.db,r['event_id'])
    assert event['payload']['candidate']['answer']=='PRIVATE CANDIDATE'
    assert event['mode']=='owner_session' and not event['payload']['candidate_displayed']

@pytest.mark.parametrize('bad',[{}, {'question':' '},{'question':'x'*1001},{'question':4},{'question':'x','variant':'candidate'}])
def test_reject_bad_questions(app,bad):
    with pytest.raises(ValueError): app.ask(bad)
    assert app.db.execute('SELECT COUNT(*) FROM events').fetchone()[0]==0

def test_snapshot_selects_latest(app):
    root=app.root/ui.dashboard.OUT
    assert app.snapshot() is None
    for stamp,body in [('20261214T184044105208Z','old'),('20261215T010000000000Z','new'),('other','ignore')]:
        path=root/stamp; path.mkdir(parents=True); (path/'index.html').write_text(body)
    assert app.snapshot()==b'new'

def test_http_routes_and_origin(tmp_path):
    # SQLite is owned by the server's thread in production; here use a fake app for transport tests.
    class Fake:
        token='fixture-token'
        def ask(self,body): return {'answer':'baseline only','status':'insufficient_evidence'}
        def snapshot(self): return b'<html>aggregate</html>'
    with ui.LocalServer(('127.0.0.1',0),ui.Handler) as s:
        s.app=Fake(); t=Thread(target=s.serve_forever,daemon=True); t.start()
        origin=f'http://127.0.0.1:{s.server_port}'
        def call(method,path,headers=None,body=None):
            c=HTTPConnection('127.0.0.1',s.server_port,timeout=3)
            try:
                c.request(method,path,body=body,headers=headers or {}); r=c.getresponse(); return r.status,r.read(),dict(r.getheaders())
            finally: c.close()
        try:
            status,body,h=call('GET','/'); assert status==200 and b'fixture-token' in body and 'Content-Security-Policy' in h
            assert call('GET','/app.js')[0]==200
            assert call('GET','/evaluation')[0]==200
            assert call('GET','/data/raw/file.pdf')[0]==404
            assert call('GET','/',{'Host':'attacker.example'})[0]==403
            hdr={'Origin':origin,'X-FinLens-Token':'fixture-token','Content-Type':'application/json'}
            assert call('POST','/api/ask',hdr,'{"question":"q"}')[0]==200
            assert call('POST','/api/ask',{**hdr,'Origin':'https://example.com'},'{"question":"q"}')[0]==403
            assert call('POST','/api/ask',{**hdr,'X-FinLens-Token':'wrong'},'{"question":"q"}')[0]==403
            assert call('POST','/api/ask',hdr,'{"question":"q","variant":"candidate"}')[0]==400
        finally: s.shutdown();t.join(3)

def test_ui_uses_text_rendering():
    js=(ui.ASSETS/'app.js').read_text(); assert 'textContent' in js and 'innerHTML' not in js
