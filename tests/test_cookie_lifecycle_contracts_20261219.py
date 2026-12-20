import pytest
from pyweb import security_cookie_policy_contract as m
from starlette.responses import Response
def policy():return m.CookiePolicy("__Host-session")

def test_validate_cookie_value():
    with pytest.raises(ValueError):m.validate_cookie_value("a;b")

def test_validate_max_age():
    with pytest.raises(ValueError):m.validate_max_age(True)

def test_cookie_options():
    assert m.cookie_options(policy())["secure"]

def test_set_checked():
    assert "HttpOnly" in m.set_checked(policy(),Response(),"abc",max_age=30).headers["set-cookie"]

def test_delete_cookie():
    assert "Max-Age=0" in m.delete_cookie(policy(),Response()).headers["set-cookie"]

def test_session_policy():
    assert m.session_policy().httponly

def test_policy_report():
    assert m.policy_report(policy())["host_only"]

def test_require_session_policy():
    with pytest.raises(ValueError):m.require_session_policy(m.CookiePolicy("session",secure=False))

def test_cookie_attributes():
    r=m.set_checked(policy(),Response(),"abc",max_age=30);assert m.cookie_attributes(r,policy().name)[0]["max-age"]=="30"

def test_assert_cookie_policy():
    r=m.set_checked(policy(),Response(),"abc",max_age=30);assert m.assert_cookie_policy(r,policy()) is r
