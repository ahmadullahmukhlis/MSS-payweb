import pytest
from pyweb.horizon_alerts import evaluate,inspect_queue,inspect_queue_windows,alert_transitions

def test_policy():
    with pytest.raises(TypeError):evaluate({"points":[]},None)

def test_report():
    with pytest.raises(ValueError):evaluate({"points":[{"done":-1,"failed":0,"retried":0}]})

def test_window():
    with pytest.raises(ValueError):inspect_queue(None,minutes=0)

def test_uncertain_transition():
    old={"points":[{"done":0,"failed":20,"retried":0}]}
    assert alert_transitions(old,{"points":[]})=={"new":(),"resolved":(),"continuing":("failure-rate",)}

def test_bad_windows():
    with pytest.raises(ValueError):inspect_queue_windows(None,[[]])
