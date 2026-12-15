import pytest
from contextlib import closing
from src import finlens_conversational as m
from test_answer_local_query import store, pilot, encode

@pytest.fixture
def remediation_store(tmp_path,store):
    _,chunks=store
    # The original synthetic fixture omits the word both from HUL commentary.
    # Use a separate representative passage with the exact source qualifier.
    vectors=[]; updated=[]
    for c in chunks:
        c=dict(c)
        if c["chunk_kind"]=="narrative_passage":
            vectors.append({"chunk_id":c["chunk_id"],"vector":encode("")})
            if c["ticker"]=="HINDUNILVR": c["text"]="Its distribution network spans over 9 million retail outlets across both urban and rural India."
        updated.append(c)
    path=tmp_path/"remediation.sqlite3"
    m.shadow.ret.write_db(path,updated,vectors)
    with closing(m.shadow.ret.read_db(path)) as db: yield db,updated

@pytest.mark.parametrize('i',range(len(m.CHECKS)))
def test_diagnostic_fixture(remediation_store,i):
    q,status,ref=m.CHECKS[i];db,_=remediation_store
    r=m.improved(q,lambda s:m.shadow.fresh.app.answer(s,db,encode))
    assert r['status']==status,(q,r)
    if ref is not None:
        assert (r.get('value')==ref if status=='answer_as_reported' else ref.casefold() in r['answer'].casefold())

def test_no_rewrite_extra_intent():
    for q in ("What were Reliance Industries' consolidated total assets as of March 31, 2024 in USD?", "What were Reliance Industries' consolidated total assets as of March 31, 2024 excluding subsidiaries?", "Compare HDFC Bank and Reliance total assets as of March 31, 2024?", "What were Reliance Industries' total assets as of March 31, 2024?", "According to HUL's FY 2025-26 annual report, how many retail outlets does its rural distribution network span?"):
        assert m.rewrite(q) is None

def test_old_ui_and_logs_separate():
    assert m.DB!=m.shadow.DB and m.ASSETS!=m.ui.ASSETS
    assert '<select' not in (m.ASSETS/'index.html').read_text()
    assert "$('company')" not in (m.ASSETS/'app.js').read_text()
    assert 'textContent' in (m.ASSETS/'app.js').read_text()
    assert 'innerHTML' not in (m.ASSETS/'app.js').read_text()

from http.client import HTTPConnection
from threading import Thread
def test_remediated_http_routes_and_origin(tmp_path):
    # SQLite is owned by the server's thread in production; here use a fake app for transport tests.
    class Fake:
        token='fixture-token'
        def ask(self,body): return {'answer':'baseline only','status':'insufficient_evidence'}
        def snapshot(self): return b'<html>aggregate</html>'
    with m.ui.LocalServer(('127.0.0.1',0),m.Handler) as s:
        s.app=Fake(); t=Thread(target=s.serve_forever,daemon=True); t.start()
        origin=f'http://127.0.0.1:{s.server_port}'
        def call(method,path,headers=None,body=None):
            c=HTTPConnection('127.0.0.1',s.server_port,timeout=3)
            try:
                c.request(method,path,body=body,headers=headers or {}); r=c.getresponse(); return r.status,r.read(),dict(r.getheaders())
            finally: c.close()
        try:
            status,body,h=call('GET','/'); assert status==200 and b'fixture-token' in body and 'Content-Security-Policy' in h
            assert b'<select' not in body and b'No company selection needed' in body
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

