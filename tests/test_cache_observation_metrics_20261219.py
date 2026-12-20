import pytest
from pyweb import distributed_cache_operation_observer as m
def sample(operation="get",status="completed",seconds=0.1):
    return {"operation":operation,"status":status,"seconds":seconds}

def test_validate_sample():
    with pytest.raises(ValueError):m.validate_sample(sample(seconds=float("nan")))

def test_CacheMetrics():
    c=m.CacheMetrics(1);c.record(sample());c.record(sample("put"));assert c.dropped==1 and c.snapshot()[0]["operation"]=="put"

def test_observed_metrics():
    from unittest.mock import Mock
    c=Mock();o,metrics=m.observed_metrics(c);o.get("a");assert metrics.snapshot()[0]["operation"]=="get"

def test_operation_samples():
    assert m.operation_samples([sample(),sample("put")],"put")== (sample("put"),)

def test_failure_ratio():
    assert m.failure_ratio([sample(),sample(status="failed")])==0.5

def test_latency_percentile():
    assert m.latency_percentile([sample(seconds=1),sample(seconds=2)],95)==2

def test_operation_report():
    assert m.operation_report([sample()],"get")["count"]==1

def test_metrics_report():
    c=m.CacheMetrics();assert m.metrics_report(c)["get"]["count"]==0

def test_budget_violations():
    assert m.budget_violations({"get":{"p95":2,"failure_ratio":0}})==("get",)

def test_require_metrics_budget():
    c=m.CacheMetrics();c.record(sample(status="failed"))
    with pytest.raises(RuntimeError):m.require_metrics_budget(c)
