import pytest
from pyweb.http_cookie_prefix_policy import validate_cookie_prefix as validate
def test_prefix():
    assert validate("session")=="session"
    assert validate("__Secure-session",secure=True)=="__Secure-session"
    assert validate("__Host-session",secure=True,path="/")=="__Host-session"
    with pytest.raises(ValueError): validate("__Secure-session")
    with pytest.raises(ValueError): validate("__Host-session",secure=True,path="/",domain="example.org")
