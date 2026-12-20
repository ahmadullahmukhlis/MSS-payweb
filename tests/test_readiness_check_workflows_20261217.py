import pytest
from pyweb import distributed_service_readiness_provider as m
def checks():return {"cache":lambda:True,"database":lambda:False}

def test_validate_checks():
    with pytest.raises(ValueError):m.validate_checks({"bad-name":lambda:True})

def test_evaluate_check():
    assert not m.evaluate_check(lambda:1)["ready"]

def test_evaluate_checks():
    assert m.evaluate_checks(checks())["database"]["ready"] is False

def test_failed_checks():
    assert m.failed_checks(m.evaluate_checks(checks()))==("database",)

def test_readiness_report():
    assert not m.readiness_report({})["ready"]

def test_require_ready():
    with pytest.raises(RuntimeError):m.require_ready(m.evaluate_checks(checks()))

def test_select_checks():
    assert tuple(m.select_checks(checks(),["cache"]))==("cache",)

def test_merge_checks():
    with pytest.raises(ValueError):m.merge_checks(checks(),checks())

def test_public_readiness_response():
    r=m.public_readiness_response(checks());assert r.status_code==503 and r.body==b'{"ready":false}'

def test_DiagnosticReadinessProvider():
    assert m.DiagnosticReadinessProvider(checks()).report()["failed"]==("database",)
