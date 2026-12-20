import pytest
from pyweb import ai_provider_request_observability as m
def sample(op="embed",outcome="completed",seconds=1):
    return {"operation":op,"outcome":outcome,"seconds":seconds}

def test_validate_observation():
    with pytest.raises(ValueError):m.validate_observation(sample(seconds=-1))

def test_ProviderMetrics():
    c=m.ProviderMetrics(1);c.record(sample());c.record(sample("complete"));assert c.snapshot()["dropped"]==1

def test_observe_provider():
    from types import SimpleNamespace
    p,c=m.observe_provider(SimpleNamespace(embed=lambda s:[1]));p.embed("a");assert len(c.snapshot()["rows"])==1

def test_select_operation():
    assert m.select_operation([sample()],"complete")==()

def test_failure_fraction():
    assert m.failure_fraction([sample(),sample(outcome="failed")])==.5

def test_latency_percentile():
    assert m.latency_percentile([sample(seconds=2),sample()],95)==2

def test_operation_report():
    assert m.operation_report([sample()],"embed")["count"]==1

def test_provider_report():
    assert m.provider_report(m.ProviderMetrics())["operations"]["embed"]["p95"] is None

def test_budget_violations():
    c=m.ProviderMetrics();c.record(sample(seconds=6));assert m.budget_violations(m.provider_report(c))==("embed",)

def test_require_provider_budget():
    c=m.ProviderMetrics();c.record(sample(outcome="failed"))
    with pytest.raises(RuntimeError):m.require_provider_budget(c)
