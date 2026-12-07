import pytest
from pyweb.http_methods import *

def test_normalize_method():
    assert normalize_method('get')=='GET'

def test_is_safe():
    assert is_safe('GET') and not is_safe('POST')

def test_is_idempotent():
    assert is_idempotent('PUT') and not is_idempotent('POST')

def test_allows_body():
    assert not allows_body('HEAD')

def test_status_allows_body():
    assert not status_allows_body(204)

def test_response_allows_body():
    assert not response_allows_body('CONNECT',200)

def test_allow_header():
    assert allow_header(['get','GET','post'])=='GET, POST'

def test_method_allowed():
    assert method_allowed('get',['GET'])

def test_status_class():
    assert status_class(503)==5

def test_successful():
    assert successful(201)

def test_redirect_status():
    assert redirect_status(307) and not redirect_status(304)

def test_error_status():
    assert error_status(404) and not error_status(200)
