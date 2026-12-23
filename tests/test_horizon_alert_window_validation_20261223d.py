import pytest
from pyweb import horizon_alerts as m
@pytest.fixture
def report():return {'points':[{'done':15,'failed':3,'retried':2}],'average_runtime_ms':1000}

def test_validate_alert_report(report):
    assert m.validate_alert_report(report)==report

def test_alert_rates(report):
    assert m.alert_rates(report)=={'failure':.15,'retry':.1}

def test_checked_alerts(report):
    assert m.checked_alerts(report)['alerts']==['failure-rate']

def test_alert_thresholds(report):
    assert m.alert_thresholds()['failure-rate']==10

def test_alert_margins(report):
    assert m.alert_margins(report)['failure-rate']==5

def test_alert_windows(report):
    assert m.alert_windows({'hour':report})['hour']['attempts']==20

def test_persistent_alerts(report):
    assert m.persistent_alerts({'a':report,'b':report})==('failure-rate',)

def test_alert_transitions(report):
    assert m.alert_transitions({'points':[]},report)['new']==('failure-rate',)

def test_require_queue_healthy(report):
    with pytest.raises(RuntimeError):m.require_queue_healthy(report)

def test_inspect_queue_windows(report):
    with pytest.raises(ValueError):m.inspect_queue_windows(None,[0])
