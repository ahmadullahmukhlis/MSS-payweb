import pytest
from pyweb import scheduler_callback_latency_observer as m
def rows():return [{"name":"a","status":"completed","duration_seconds":2},{"name":"a","status":"failed","duration_seconds":4}]

def test_validate_observations():
    with pytest.raises(ValueError):
        m.validate_observations([{"name":"a","status":"completed","duration_seconds":float("nan")}])

def test_duration_samples():
    assert m.duration_samples(rows(),"a")== (2,4)

def test_mean_duration():
    assert m.mean_duration(rows())==3

def test_max_duration():
    assert m.max_duration(rows())==4

def test_percentile_duration():
    assert m.percentile_duration(rows(),95)==4

def test_slow_callbacks():
    assert len(m.slow_callbacks(rows(),3))==1

def test_callback_status_counts():
    assert m.callback_status_counts(rows())=={"completed":1,"failed":1}

def test_callback_latency_report():
    assert m.callback_latency_report(rows())["p95"]==4

def test_latency_by_name():
    assert m.latency_by_name(rows())["a"]["count"]==2

def test_require_latency_budget():
    with pytest.raises(RuntimeError):
        m.require_latency_budget(rows(),3)
