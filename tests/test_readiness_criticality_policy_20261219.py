import pytest
from pyweb import deployment_readiness_aggregate_probes as m
def good():return True
def bad():return False

def test_validate_probe_catalog():
    with pytest.raises(ValueError):m.validate_probe_catalog({"db":good},{"db":bad})

def test_validate_latency_limit():
    with pytest.raises(ValueError):m.validate_latency_limit(float("nan"))

def test_evaluate_probe():
    t=iter([0,6]);assert m.evaluate_probe(good,clock=lambda:next(t))["slow"]

def test_evaluate_catalog():
    assert m.evaluate_catalog({"db":good},{"mail":bad})["ready"]

def test_failed_required():
    assert m.failed_required(m.evaluate_catalog({"db":bad}))==("db",)

def test_degraded_optional():
    assert m.degraded_optional(m.evaluate_catalog({"db":good},{"mail":bad}))==("mail",)

def test_slow_probes():
    assert m.slow_probes({"probes":{"db":{"slow":True}}})==("db",)

def test_readiness_summary():
    assert m.readiness_summary(m.evaluate_catalog({"db":good},{"mail":bad}))["optional_failures"]==1

def test_require_readiness():
    with pytest.raises(RuntimeError):m.require_readiness(m.evaluate_catalog({"db":bad}))

def test_public_readiness_response():
    r=m.public_readiness_response(m.evaluate_catalog({"db":bad}));assert r.status_code==503 and b"db" not in r.body
