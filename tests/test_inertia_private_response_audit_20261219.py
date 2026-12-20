import pytest
from pyweb import inertia_page_security_response_contract as m
from starlette.responses import Response
def response():return Response(headers={"cache-control":"no-store","x-content-type-options":"nosniff","vary":"X-Inertia"})

def test_header_tokens():
    assert m.header_tokens(response(),"vary")=={"x-inertia"}

def test_has_no_store():
    assert m.has_no_store(response())

def test_has_nosniff():
    assert m.has_nosniff(response())

def test_has_inertia_vary():
    assert not m.has_inertia_vary(Response())

def test_has_cache_validators():
    assert m.has_cache_validators(Response(headers={"etag":"x"}))

def test_security_report():
    assert m.security_report(response())=={"no_store":True,"nosniff":True,"vary":True,"cache_validators":False}

def test_security_violations():
    assert m.security_violations(response())==()

def test_assert_strict_private_page():
    with pytest.raises(AssertionError):m.assert_strict_private_page(Response())

def test_assert_private_pages():
    assert len(m.assert_private_pages([response()]))==1

def test_assert_private_json():
    r=response();r.headers["content-type"]="application/json";r.headers["x-inertia"]="true";assert m.assert_private_json(r) is r
