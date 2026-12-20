import pytest
from pyweb.http_forwarded_port import origin_port
def test_ports():
    assert origin_port("http://example.org")==80
    assert origin_port("https://example.org")==443
    assert origin_port("https://[::1]:8443")==8443
    with pytest.raises(ValueError): origin_port("https://example.org:0")
    with pytest.raises(ValueError): origin_port("ftp://example.org")
