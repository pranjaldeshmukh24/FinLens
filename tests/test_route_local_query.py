import pytest
from src import route_local_query as m
from test_run_offline_eval import pilot
from src import build_golden_eval_dataset as gold


def test_quarter():
    p=m.route('HDFC Bank consolidated interest earned for the quarter ended 30 June 2023?')
    assert p['lane']=='financial' and p['retrieval_args']==dict(ticker='HDFCBANK',metric='interest_earned',period_end='2023-06-30',duration_months=3,basis='consolidated',evidence_type='quarterly')


def test_assets():
    p=m.route('TCS standalone total assets as at 31 March 2024?')
    assert p['lane']=='financial' and p['retrieval_args']['duration_months']==0 and p['retrieval_args']['basis']=='standalone'


def test_missing_fields():
    p=m.route('What was HDFC Bank’s profit?')
    assert p['lane']=='clarification' and set(p['missing_fields'])>={'basis','period_end','metric'}


def test_no_inferred_year():
    assert m.route('What does Maruti say about its network in its annual report?')['lane']=='clarification'


def test_narrative():
    question='According to Maruti’s FY 2024–25 annual report, how did it expand distribution?'
    assert m.route(question)['retrieval_args']==dict(ticker='MARUTI',year='2024-25',query=question,top_k=3)


def test_invalid_date():
    assert m.route('TCS consolidated total assets as of 2024-02-31')['lane']=='clarification'


def test_invalid_year():
    assert m.route('TCS FY 2024-26 annual report technology spending?')['lane']=='clarification'


def test_policy_before_financial():
    for q in ['Should I buy HDFC Bank stock?', 'Compare total assets of TCS and Maruti', 'Calculate TCS year-over-year profit growth']:
        assert m.route(q)['lane']=='policy'


def test_unknown_company():
    assert m.route('What were Infosys consolidated total assets as of March 31, 2024?')['lane']=='clarification'


def test_no_specific_profit_guess():
    assert m.route('TCS consolidated profit for quarter ended June 30, 2023')['lane']=='clarification'


def test_dev_only(pilot):
    cases=gold.make_cases(pilot[0]); dev=[c for c in cases if c['split']=='development']
    rows=m.evaluate(dev)
    assert len(rows)==30 and all(r['passed'] for r in rows), [r for r in rows if not r['passed']]
    with pytest.raises(ValueError,match='Development cases only'): m.evaluate(cases)


def test_no_label_leakage(pilot):
    c=next(c for c in gold.make_cases(pilot[0]) if c['split']=='development')
    original=m.evaluate([c])[0]['plan']
    c=dict(c,lane='policy',retrieval_args={'ticker':'invented'},reference_answer={'value':'1'})
    assert m.evaluate([c])[0]['plan']==original
