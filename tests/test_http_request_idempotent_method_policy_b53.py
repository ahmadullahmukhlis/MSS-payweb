import pytest
from pyweb.http_request_idempotent_method_policy import retry_decision as decide,RetryDecision
def d(method,**kw):return decide(method,body_replayable=True,**kw)

def test_safe():
    assert d('get')==RetryDecision(True,'safe-method')

def test_head():
    assert d('HEAD').allowed

def test_options():
    assert d('OPTIONS').allowed

def test_default_put():
    assert not d('PUT').allowed

def test_confirmed_put():
    assert d('PUT',application_idempotency=True)==RetryDecision(True,'application-idempotency')

def test_confirmed_delete():
    assert d('DELETE',application_idempotency=True).allowed

def test_post_denied():
    assert not d('POST',application_idempotency=True).allowed

def test_provider():
    assert d('PATCH',provider_idempotency=True).allowed

def test_not_replayable():
    assert not decide('PUT',body_replayable=False,application_idempotency=True).allowed

def test_invalid_flag():
    with pytest.raises(ValueError):d('PUT',application_idempotency=1)
