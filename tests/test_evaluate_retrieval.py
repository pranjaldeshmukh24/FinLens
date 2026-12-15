from evaluate_retrieval import score

def hit(rank,*ids): return {'rank':rank,'complete_fact_ids':list(ids)}

def test_second_rank():
    s=score({'a'},[[hit(1,'b'),hit(2,'a')]],2)
    assert s['recall']==1 and s['reciprocal_rank']==.5

def test_partial_coverage():
    s=score({'a','b'},[[hit(1,'a')]],1)
    assert s['recall']==.5 and s['all_evidence']==0

def test_union_no_double_count():
    s=score({'a','b'},[[hit(1,'a')],[hit(1,'a'),hit(2,'b')]],2)
    assert s['recall']==1 and s['all_evidence']==1

def test_no_hit():
    assert score({'a'},[[]],5)['reciprocal_rank']==0

def test_cutoff():
    assert score({'a'},[[hit(1,'b'),hit(2,'a')]],1)['hit']==0
