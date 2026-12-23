import pytest
from types import SimpleNamespace
from unittest.mock import Mock
from pyweb import horizon_delivery as m
@pytest.fixture
def states():return [{'code':'failure-rate','active':True,'observed_at':100},{'code':'retry-rate','active':False,'observed_at':120}]

def test_alert_namespace(states):
    assert m.alert_namespace('prod-1')=='prod-1'

def test_alert_code_selection(states):
    with pytest.raises(ValueError):m.alert_code_selection(['unknown'])

def test_alert_state_inventory(states):
    with pytest.raises(PermissionError):m.alert_state_inventory(None,'prod',1,lambda *a:False)

def test_validate_alert_states(states):
    assert len(m.validate_alert_states(states))==2

def test_active_alert_codes(states):
    assert m.active_alert_codes(states)==('failure-rate',)

def test_alert_state_missing(states):
    assert m.alert_state_missing(states)==('average-runtime',)

def test_alert_state_staleness(states):
    assert m.alert_state_staleness(states,now=150,maximum_age=40)==('failure-rate',)

def test_alert_state_diff(states):
    assert m.alert_state_diff(states,[{'code':'failure-rate','active':False,'observed_at':130}])['resolved']==('failure-rate',)

def test_alert_state_report(states):
    assert m.alert_state_report(states,now=150,maximum_age=100)['active']==('failure-rate',)

def test_require_alert_state_ready(states):
    with pytest.raises(RuntimeError):m.require_alert_state_ready(states,now=150,maximum_age=100)
