import pytest
from starlette.responses import Response
from pyweb.security_cookie_policy_contract import CookiePolicy
from pyweb.security_cookie_lifetime_policy import CookieLifetime
def life(): return CookieLifetime(CookiePolicy('session',path='/account'),maximum_age=60)

def test_issue_age():
    assert 'Max-Age=60' in life().issue(Response(),'token',age=60).headers['set-cookie']

def test_secure():
    assert 'Secure' in life().issue(Response(),'token',age=1).headers['set-cookie']

def test_httponly():
    assert 'HttpOnly' in life().issue(Response(),'token',age=1).headers['set-cookie']

def test_scope():
    assert 'Path=/account' in life().issue(Response(),'token',age=1).headers['set-cookie']

def test_clear_scope():
    assert 'Path=/account' in life().clear(Response()).headers['set-cookie']

def test_clear_age():
    assert 'Max-Age=0' in life().clear(Response()).headers['set-cookie']

def test_maximum():
    with pytest.raises(ValueError): life().issue(Response(),'token',age=61)

def test_zero_age():
    with pytest.raises(ValueError): life().issue(Response(),'token',age=0)

def test_newline():
    with pytest.raises(ValueError): life().issue(Response(),'x\ny',age=1)

def test_boolean_age():
    with pytest.raises(ValueError): life().issue(Response(),'token',age=True)
