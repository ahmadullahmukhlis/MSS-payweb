import pytest
from pyweb.http_cookie_prefix_policy import validate_cookie_prefix

def test_cookie_prefix_case():
    for name in ("__Secure-id","__secure-id","__HOST-id"):
        with pytest.raises(ValueError):validate_cookie_prefix(name)
    assert validate_cookie_prefix("__host-id",secure=True,path="/")=="__host-id"
    with pytest.raises(ValueError):validate_cookie_prefix("__Host-id",secure=True,path="/",domain="example.org")
