import pytest
from pyweb.http_forwarded_port import canonical_origin,same_origin,origin_inventory

def test_ipv6_canonicalization():
    assert canonical_origin("https://[2001:0DB8:0:0:0:0:0:1]:443")=="https://[2001:db8::1]"
    assert same_origin("http://[0:0:0:0:0:0:0:1]","http://[::1]:80")
    assert origin_inventory(["https://[::1]","https://[0:0:0:0:0:0:0:1]"])==("https://[::1]",)
    assert not same_origin("https://[::1]:444","https://[::1]")

def test_invalid_zone():
    with pytest.raises(ValueError):canonical_origin("http://[fe80::1%25eth0]")
