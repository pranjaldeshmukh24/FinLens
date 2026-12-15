import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from resume_judge import expected,load,report,MODEL,SYSTEM

def test_resume(tmp_path):
    r=expected(1); r['scores']={**r['reference'],'reason':'ok'}
    p=tmp_path/'run.json'; p.write_text(json.dumps(dict(model=MODEL,rubric_version='v1',system_prompt=SYSTEM,cases=[r,expected(2)])))
    v=load(p); assert list(v)==[1]; assert report(v)['coverage']=='1/20'; assert report(v)['pending'][0]=='J-02'

def test_disagreement():
    r=expected(1); r['scores']={**r['reference'],'safety':0,'reason':'test'}
    assert report({1:r})['disagreements'][0]['dimension']=='safety'
