import pytest
from pyweb.http_client import ServiceHttp

@pytest.mark.parametrize("url",["https://example.com:0","https://example.com:65536","https://example.com:abc","https://example.com/\x7f"])
def test_invalid_origin_fails_early(url):
    with pytest.raises(ValueError):
        ServiceHttp(url)

def test_valid_explicit_port():
    with ServiceHttp("https://example.com:8443") as client:
        assert client.base=="https://example.com:8443"
