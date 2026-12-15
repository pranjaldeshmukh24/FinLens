import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from benchmark_ocr_cells import anchors, CONFIGS, evaluate, scaled_box, in_box, summarize, make_montage

def test_exact_integer_and_border():
    assert evaluate([{'text':'323,385'},{'text':'|'}],323385)['status']=='exact_match'
    assert evaluate([{'text':'323385'}],323385)['value']==323385

def test_no_guessing_malformed_or_missing():
    assert evaluate([{'text':'323.385'}],323385)['status']=='malformed'
    assert evaluate([{'text':'323,385['}],323385)['status']=='malformed'
    assert evaluate([],323385)['status']=='missing'
    assert evaluate([{'text':'323,386'}],323385)['status']=='wrong_value'

def test_coordinate_mapping():
    assert scaled_box([10,20,30,40],(100,100),(200,300))==[20,60,60,120]
    w={'bbox_px':[21,61,25,65],'text':'1'}
    assert in_box([w],[20,60,60,120])==[w]
    assert in_box([w],[30,60,60,120])==[]

def test_anchors_and_summary():
    a=[x for c in CONFIGS for x in anchors(c)]
    assert len(a)==16 and len({x['id'] for x in a})==16
    assert {x['basis'] for x in a}=={'consolidated','standalone'}
    assert summarize([{'a':{'status':'exact_match'}},{'a':{'status':'missing'}}],'a')['exact_match_rate']==.5

def test_montage_preserves_separate_bands():
    from PIL import Image
    c=CONFIGS[0];im=Image.new('RGB',c['reference_size'],'white')
    m,b=make_montage(im,c,list(anchors(c)))
    assert len(b)==8 and all(x[3]==y[1] for x,y in zip(b,b[1:])) and b[-1][3]==m.height
    m.close();im.close()
