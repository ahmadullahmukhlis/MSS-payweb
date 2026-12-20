import pytest
from pyweb.http_origin_normalization import normalize_origin
def test_origin():
    assert normalize_origin("https://EXAMPLE.org:443")=="https://example.org"
    assert normalize_origin("http://example.org:8080")=="http://example.org:8080"
    assert normalize_origin("https://[::1]")=="https://[::1]"
    with pytest.raises(ValueError): normalize_origin("https://user@example.org")
    with pytest.raises(ValueError): normalize_origin("https://example.org/path")
