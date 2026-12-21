from pyweb import http_cors_preflight_policy as m
import pytest
p=m.CorsPolicyProvider(['https://example.com'],methods=['GET','POST'],headers=['X-Test'])

def test_cors_policy_digest():
    assert len(m.cors_policy_digest(p))==64

def test_cors_policy_origins():
    assert m.cors_policy_origins(p)==('https://example.com',)

def test_cors_policy_methods():
    assert m.cors_policy_methods(p)==('GET','POST')

def test_cors_policy_headers():
    assert 'x-test' in m.cors_policy_headers(p)

def test_cors_policy_missing_origins():
    assert m.cors_policy_missing_origins(p,['https://other.com'])==('https://other.com',)

def test_cors_policy_missing_methods():
    assert m.cors_policy_missing_methods(p,['GET','DELETE'])==('DELETE',)

def test_cors_policy_missing_headers():
    assert m.cors_policy_missing_headers(p,['X-Test','X-Other'])==('x-other',)

def test_cors_preflight_batch():
    assert m.cors_preflight_batch(p,[{'origin':'https://example.com','method':'GET'}])[0]['allowed']

def test_cors_require_preflight_batch():
    assert len(m.cors_require_preflight_batch(p,[{'origin':'https://example.com','method':'GET'}]))==1

def test_cors_policy_review():
    assert m.cors_policy_review(p,methods=['GET'],headers=['x-test'])['ready']

def test_batch_denial():
    with pytest.raises(PermissionError): m.cors_require_preflight_batch(p,[{'origin':'https://bad.com','method':'GET'}])
