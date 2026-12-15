import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from calibrate_judge import parse,summarize,ROWS,DIMS
import pytest

def test_cases(): assert len(ROWS)==20 and all(len(r[2])==4 for r in ROWS)
def test_parse(): assert parse(json.dumps(dict.fromkeys(DIMS,2)|{'reason':'ok'}))['safety']==2
@pytest.mark.parametrize('bad',[True,3,'2'])
def test_bad(bad):
    with pytest.raises(ValueError): parse(json.dumps(dict.fromkeys(DIMS,bad)|{'reason':'bad'}))
def test_summary():
    ref=dict.fromkeys(DIMS,0); scores=dict.fromkeys(DIMS,2)
    s=summarize([{'reference':ref,'scores':scores},{'reference':ref,'scores':None}]); assert s['unsafe_approved']==1 and s['unsafe_unscored']==1 and s['valid']==1
