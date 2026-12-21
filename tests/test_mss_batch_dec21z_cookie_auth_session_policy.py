from pyweb import http_cookie_prefix_policy as m
from starlette.responses import Response
import pytest

def test_auth_cookie_attributes():
    assert m.auth_cookie_attributes('__Host-session')['httponly']

def test_auth_cookie_set():
    assert 'HttpOnly' in m.auth_cookie_set(Response(),'__Host-session','abc').headers['set-cookie']

def test_auth_cookie_delete():
    assert 'Max-Age=0' in m.auth_cookie_delete(Response(),'__Host-session').headers['set-cookie']

def test_cookie_request_pairs():
    assert m.cookie_request_pairs('a=1; b=2')=={'a':'1','b':'2'}

def test_cookie_request_value():
    assert m.cookie_request_value('a=1','a')=='1'

def test_cookie_header_inventory():
    assert m.cookie_header_inventory(['a=1','b=2'])=={'a':'1','b':'2'}

def test_cookie_require_value():
    assert m.cookie_require_value(['a=1'],'a')=='1'

def test_cookie_match():
    assert m.cookie_match(['a=1'],'a','1')

def test_cookie_names():
    assert m.cookie_names(['a=1','b=2'])==('a','b')

def test_auth_cookie_dependency():
    assert callable(m.auth_cookie_dependency('__Host-session'))

def test_duplicate_cookie():
    with pytest.raises(ValueError): m.cookie_header_inventory(['a=1','a=2'])
