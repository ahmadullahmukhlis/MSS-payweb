import pytest
from pyweb.http_origin_normalization import normalize_origin,origin_inventory

@pytest.mark.parametrize("value",["https://example.com:0","https://example.com:","https://[fe80::1%25eth0]","https://example.com\\","https://"+("a"*63+".")*4+"org"])
def test_reject_invalid_direct_origins(value):
    with pytest.raises(ValueError):normalize_origin(value)
    with pytest.raises(ValueError):origin_inventory([value])

def test_canonical():
    assert normalize_origin("https://EXAMPLE.COM:443/")=="https://example.com"
    assert normalize_origin("http://[0:0:0:0:0:0:0:1]:80")=="http://[::1]"
