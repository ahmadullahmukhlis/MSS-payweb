import pytest
from pyweb.http_forwarded_port import origin_port

def test_origin_port():
    assert origin_port("https://example.com")==443
    assert origin_port("http://example.com:8080")==8080
    for origin in ("https://example.com:","https://example.com:0","https://example.com\\evil"):
        with pytest.raises(ValueError):origin_port(origin)
