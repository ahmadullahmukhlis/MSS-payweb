import pytest
from pyweb.deployment_readiness_hysteresis import ReadinessHysteresis
def step(h,v): return h.observe({'ready':v})

def test_initial():
    assert not step(ReadinessHysteresis(),True)['ready']

def test_success_threshold():
    h=ReadinessHysteresis();step(h,True)
    assert step(h,True)['changed']

def test_failure_threshold():
    h=ReadinessHysteresis(initial=True);assert step(h,False)['ready']
    assert not step(h,False)['ready']

def test_reset_success():
    h=ReadinessHysteresis();step(h,True);step(h,False)
    assert step(h,True)['success_streak']==1

def test_reset_failure():
    h=ReadinessHysteresis(initial=True);step(h,False);step(h,True)
    assert step(h,False)['failure_streak']==1

def test_saturating():
    h=ReadinessHysteresis(successes=1);step(h,True)
    assert step(h,True)['success_streak']==1

def test_no_transition():
    assert not step(ReadinessHysteresis(),False)['changed']

def test_immediate():
    assert step(ReadinessHysteresis(successes=1),True)['ready']

def test_invalid_policy():
    with pytest.raises(ValueError): ReadinessHysteresis(failures=0)

def test_invalid_report():
    with pytest.raises(ValueError): step(ReadinessHysteresis(),1)
