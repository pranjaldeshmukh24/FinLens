import copy
import pytest
from src import build_final_dashboard as d


def first_run():
    rows=[]
    for i,c in enumerate(d.ev.CASES,1):
        expected=c[1];failed=i in (7,8,9)
        rows.append({'test':i,'expected':expected,'actual':'restricted' if failed else ('insufficient_evidence' if expected=='nonanswer' else expected),'passed':not failed,'checks':{'status':not failed},'unexpected_answer':False})
    rows.append({'test':25,'expected':'clarify','actual':'clarify','passed':True,'checks':{'cross_session_context_rejected':True},'unexpected_answer':False})
    s=d.ev.summarize(rows);s.update(authorization_sha256=d.AUTH,serving_code_sha256=d.SERVING,evaluation_code_sha256=d.EVAL)
    return s


def test_first_run_counts():
    s=d.validate_final(first_run())
    assert (s['passed'],s['answerable_passed'],s['nonanswer_passed'])==(22,8,14)
    assert not s['all_checks_passed'] and s['failed_tests']==[7,8,9]

@pytest.mark.parametrize('key,value',[('passed',25),('authorization_sha256','changed'),('dataset_sha256','changed')])
def test_reject_inconsistent_summary(key,value):
    s=first_run();s[key]=value
    with pytest.raises(ValueError):d.validate_final(s)


def test_render_separate_metrics():
    f=d.validate_final(first_run());v={'matches':6,'labeled':8,'false_passes':2,'label_fail':2,'failure_detection_rate':0.0}
    h={'approved_records':15,'reserved':{'passed':35,'cases':40},'online':{'by_mode':{}},'judge':{'model_calls':50,'groups':{'smoke':{'hybrid':v}}}}
    l={'turns':7,'routes':{'authorized_pair':5,'unsupported_operation':1,'context_clarification':1},'statuses':{'reported_comparison':3,'reported_calculation':2,'restricted':1,'clarify':1},'single_lookup_shadow':{'by_mode':{'owner_session':{'events':0}}}}
    k={'software_passed':659,'software_cases':659,'remediation_after':12,'remediation_cases':12,'integration_pair_passed':12,'integration_single_passed':12,'integration_cases_each':12,'browser_smoke_passed':6,'browser_smoke_cases':6,'browser_checks_confirmed':3,'browser_checks_total':3,'source':'Owner-reported'}
    s=d.render({'generated_at':'fixture','final':f,'historical':h,'latest':l,'arithmetic':{'passed':10,'cases':10,'authorized_pairs':4},'reported_diagnostics':k,'stages':[]})
    assert '22/25 (88.0%)' in s and '8/11 (72.7%)' in s and '14/14 (100.0%)' in s
    assert 'Single-lookup shadow events: 0' in s and 'Production release blocked' in s and '35/40 (87.5%)' in s
    assert '<script' not in s
