import pytest
from pyweb.http_client_origin_policy import OriginPolicy

def test_origin():
    policy=OriginPolicy(["https://api.example.org"])
    assert policy.check("https://api.example.org/v1")
    with pytest.raises(PermissionError):policy.check("https://api.example.org.evil.org")
    with pytest.raises(ValueError):policy.check("https://user@api.example.org")
    with pytest.raises(ValueError):policy.request(None,"GET","https://api.example.org",follow_redirects=True)
