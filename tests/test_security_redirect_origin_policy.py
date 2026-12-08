import pytest
from pyweb.security_redirect_origin_policy import RedirectPolicy
def test_redirect():
    policy=RedirectPolicy(["https://example.org"])
    assert policy.validate("https://example.org/path")=="https://example.org/path"
    for url in ("https://example.org.evil.test","https://example.org@evil.test","//example.org","http://example.org","https://example.org:444"):
        with pytest.raises(ValueError):policy.validate(url)
