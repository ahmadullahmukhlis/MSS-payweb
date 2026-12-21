import pytest
from starlette.responses import Response
from pyweb import http_cookie_prefix_policy as c
def test_samesite(): assert c.cookie_samesite("LAX")=="lax"
def test_path():
    assert c.cookie_path("/api")=="/api"
    with pytest.raises(ValueError): c.cookie_path("/;x")
def test_domain(): assert c.cookie_domain("EXAMPLE.COM")=="example.com"
def test_attributes():
    assert c.cookie_attributes("__Host-session")["secure"]
    with pytest.raises(ValueError): c.cookie_attributes("session",secure=False,samesite="none")
def test_value():
    assert c.cookie_value("abc-123")=="abc-123"
    with pytest.raises(ValueError): c.cookie_value("x;y")
def test_age():
    assert c.cookie_max_age(3600)==3600
    with pytest.raises(ValueError): c.cookie_max_age(-1)
def test_set(): assert "HttpOnly" in c.secure_set_cookie(Response(),"__Host-session","abc").headers["set-cookie"]
def test_delete(): assert "Max-Age=0" in c.secure_delete_cookie(Response(),"__Host-session").headers["set-cookie"]
def test_host(): assert c.host_cookie_name("session")=="__Host-session"
def test_secure(): assert c.secure_cookie_name("session")=="__Secure-session"
