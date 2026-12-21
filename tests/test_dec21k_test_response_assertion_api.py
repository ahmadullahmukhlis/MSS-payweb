import pytest
import httpx
from pyweb.test_response import TestResponse

def response(status=200, **kwargs):
    return TestResponse(httpx.Response(status, **kwargs))

def test_assert_ok():
    assert response().assert_ok()
    with pytest.raises(AssertionError): response(201).assert_ok()

def test_assert_created():
    assert response(201).assert_created()
    with pytest.raises(AssertionError): response().assert_created()

def test_assert_unauthorized():
    assert response(401).assert_unauthorized()
    with pytest.raises(AssertionError): response(403).assert_unauthorized()

def test_assert_forbidden():
    assert response(403).assert_forbidden()
    with pytest.raises(AssertionError): response(401).assert_forbidden()

def test_assert_not_found():
    assert response(404).assert_not_found()
    with pytest.raises(AssertionError): response(400).assert_not_found()

def test_assert_unprocessable():
    assert response(422).assert_unprocessable()
    with pytest.raises(AssertionError): response(400).assert_unprocessable()

def test_assert_too_many_requests():
    assert response(429).assert_too_many_requests()
    with pytest.raises(AssertionError): response(503).assert_too_many_requests()

def test_assert_header_values():
    assert response(headers=[('X-Test','a'),('X-Test','b')]).assert_header_values('x-test',['a','b'])
    with pytest.raises(AssertionError): response(headers={'x-test':'a'}).assert_header_values('x-test',['b'])

def test_assert_json_missing_item():
    assert response(json={'items':[1]}).assert_json_missing_item('/items',True)
    with pytest.raises(AssertionError): response(json={'items':[1]}).assert_json_missing_item('/items',1)

def test_assert_body_length():
    assert response(content=b'abc').assert_body_length(3)
    with pytest.raises(AssertionError): response(content=b'abc').assert_body_length(2)
