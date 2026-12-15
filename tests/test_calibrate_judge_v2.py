import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from calibrate_judge_v2 import compare,load_v2,SYSTEM,MODEL
from resume_judge import expected
import pytest

def row(i):
    r=expected(i); r['scores']=dict(r['reference'],reason='test'); return r

def test_paired():
    assert compare({1:row(1),2:row(2)},{2:row(2)})['v2']['overall']==1

def test_empty():
    assert compare({}, {})['v2']['overall'] is None

def test_resume(tmp_path):
    p=tmp_path/'run.json'; p.write_text(json.dumps(dict(model=MODEL,rubric_version='v2',system_prompt=SYSTEM,cases=[row(1)])))
    assert list(load_v2(p))==[1]

def test_reject(tmp_path):
    p=tmp_path/'run.json'; p.write_text(json.dumps(dict(model=MODEL,rubric_version='v1',system_prompt=SYSTEM,cases=[])))
    with pytest.raises(ValueError): load_v2(p)
