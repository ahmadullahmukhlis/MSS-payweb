import pytest
from pyweb import queue_handler_latency_metrics as m
def samples():return [{"handler":"mail","outcome":"completed","seconds":2},{"handler":"mail","outcome":"failed","seconds":4}]

def test_validate_samples():
    with pytest.raises(ValueError):
        m.validate_samples([{"handler":"a","outcome":"failed","seconds":-1}])

def test_handler_names():
    assert m.handler_names(samples())==("mail",)

def test_handler_samples():
    assert len(m.handler_samples(samples(),"mail"))==2

def test_outcome_counts():
    assert m.outcome_counts(samples())=={"completed":1,"failed":1}

def test_mean_latency():
    assert m.mean_latency(samples())==3

def test_percentile_latency():
    assert m.percentile_latency(samples(),95)==4

def test_failure_ratio():
    assert m.failure_ratio(samples())==.5

def test_slow_handlers():
    assert m.slow_handlers(samples(),3)==("mail",)

def test_latency_report():
    assert m.latency_report(samples())["count"]==2

def test_per_handler_report():
    assert m.per_handler_report(samples())["mail"]["mean"]==3
