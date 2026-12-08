import pytest
from starlette.responses import Response
from pyweb.security_cookie_policy_contract import CookiePolicy
def test_cookie():
    with pytest.raises(ValueError):CookiePolicy("__Host-session",domain="example.org")
    with pytest.raises(ValueError):CookiePolicy("session",secure=False,samesite="none")
    response=Response()
    CookiePolicy("__Host-session").set(response,"synthetic",max_age=60)
    assert "Secure" in response.headers["set-cookie"] and "HttpOnly" in response.headers["set-cookie"]
