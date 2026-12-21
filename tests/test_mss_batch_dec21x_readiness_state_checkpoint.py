from pyweb.deployment_readiness_hysteresis import ReadinessHysteresis as R
import pytest
def make():
    r=R(successes=2,failures=3)
    r.observe({'ready':True})
    return r

def test_snapshot():
    assert make().snapshot()['success_streak']==1

def test_pending_successes():
    assert make().pending_successes()==1

def test_pending_failures():
    assert make().pending_failures()==0

def test_reset():
    assert make().reset(initial=True)['ready']

def test_policy():
    assert make().policy()=={'successes':2,'failures':3}

def test_clone():
    assert make().clone().snapshot()==make().snapshot()

def test_observe_many():
    assert make().observe_many([{'ready':True}])[0]['changed']

def test_preview_reports():
    assert make().preview_reports([{'ready':True}])[0]['ready']

def test_require_ready():
    assert R(initial=True).require_ready()

def test_readiness_report():
    assert make().readiness_report()['until_ready']==1
