import pytest
from pyweb import events_listener_outcome_observer as m
def rows():return [{"event":"a","outcome":"completed","seconds":2},{"event":"a","outcome":"failed","seconds":4}]

def test_validate_outcome():
    with pytest.raises(ValueError):m.validate_outcome({**rows()[0],"seconds":-1})

def test_validate_outcomes():
    assert len(m.validate_outcomes(rows()))==2

def test_event_counts():
    assert m.event_counts(rows())=={"a":2}

def test_outcome_counts():
    assert m.outcome_counts(rows())=={"completed":1,"failed":1}

def test_failed_events():
    assert m.failed_events(rows())==("a",)

def test_mean_seconds():
    assert m.mean_seconds(rows())==3

def test_slow_listeners():
    assert len(m.slow_listeners(rows(),3))==1

def test_outcome_report():
    assert m.outcome_report(rows())["failure_ratio"]==.5

def test_event_reports():
    assert m.event_reports(rows())["a"]["count"]==2

def test_OutcomeRecorder():
    r=m.OutcomeRecorder(1);r(rows()[0]);r(rows()[1]);assert r.report()["dropped"]==1
