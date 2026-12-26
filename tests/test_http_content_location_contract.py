import pytest
from pyweb.http_content_location_contract import *
BASE="https://example.org/a/b"

def test_validate():
    assert validate_location("/a") == "/a"
    with pytest.raises(ValueError): validate_location("/a#")
def test_origin(): assert location_origin(BASE)==("https","example.org",443)
def test_resolve(): assert resolve_location(BASE,"c")=="https://example.org/a/c"
def test_path(): assert location_path(BASE,"/x?q=1")=="/x"
def test_query(): assert location_query(BASE,"/x?q=1")=="q=1"
def test_absolute(): assert location_absolute(BASE) and not location_absolute("/a")
def test_same_origin():
    assert not location_same_origin(BASE,"//other.org/x")
    assert not location_same_origin(BASE,"/a%zz")
def test_same_resource(): assert location_same_resource(BASE,"/x","https://example.org:443/x")
def test_headers(): assert location_headers(BASE,"/x")=={"Content-Location":"/x"}
def test_optional(): assert optional_location(BASE,None) is None
