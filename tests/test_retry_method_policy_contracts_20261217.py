import pytest
from pyweb import http_request_idempotent_method_policy as m
def safe():return m.retry_decision("GET",body_replayable=True)

def test_validate_method():
    with pytest.raises(ValueError):m.validate_method("ſ")

def test_safe_method():
    assert m.safe_method("get")

def test_mutation_method():
    assert m.mutation_method("POST")

def test_idempotency_required():
    assert m.idempotency_required("PUT")

def test_checked_decision():
    assert not m.checked_decision("POST",body_replayable=True).allowed

def test_decision_report():
    assert m.decision_report("GET",body_replayable=False)["reason"]=="body-not-replayable"

def test_retry_allowed():
    assert m.retry_allowed("GET",attempt=2,max_attempts=2,body_replayable=True).reason=="attempt-budget-exhausted"

def test_require_retry():
    with pytest.raises(PermissionError):m.require_retry("POST",body_replayable=True)

def test_batch_decisions():
    assert m.batch_decisions([{"method":"GET","body_replayable":True}])[0]["allowed"]

def test_retry_summary():
    assert m.retry_summary([{"method":"POST","body_replayable":True}])["denied"]==1
