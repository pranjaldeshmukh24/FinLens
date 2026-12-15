from evaluate_answers import score

def test_lookup():
    assert score(dict(status='answered',value='70698',unit='INR crore'),dict(status='answered',answer='TCS (consolidated): INR 70,698 crore. [PDF]'))['correct']
def test_wrong_number():
    assert not score(dict(status='answered',value='70698',unit='INR crore'),dict(status='answered',answer='TCS (consolidated): INR 70,699 crore.'))['correct']
def test_wrong_unit():
    assert not score(dict(status='answered',value='70698',unit='INR crore'),dict(status='answered',answer='TCS (consolidated): INR 70,698 million.'))['correct']
def test_calculation():
    assert score(dict(status='calculated',value='9.65',unit='%'),dict(status='calculated',answer='TCS (consolidated): 9.65 %.'))['correct']
def test_missing_answer():
    assert not score(dict(status='answered',value='1',unit='INR crore'),dict(status='answered',answer=''))['correct']
def test_nonanswer():
    assert score(dict(status='unsupported',value=None),dict(status='unsupported'))['correct']
    assert not score(dict(status='clarification_required',value=None),dict(status='unsupported'))['correct']
