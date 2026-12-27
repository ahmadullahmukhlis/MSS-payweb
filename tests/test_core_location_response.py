import pytest
from starlette.responses import Response
from pyweb.http_content_location_contract import *
BASE="https://example.com/a"
def test_parse():
    assert content_location_from_headers(BASE,[(b"content-location",b"/b")])=="https://example.com/b"
    with pytest.raises(ValueError):content_location_from_headers(BASE,[(b"content-location",b"/b")]*2)
def test_response():
    assert content_location_response(Response(),BASE,"/b").headers["content-location"]=="/b"
    with pytest.raises(ValueError):content_location_response(Response(),BASE,"https://other.example/")
def test_require():
    with pytest.raises(ValueError):content_location_require(BASE,[])
def test_match():
    assert content_location_matches(BASE,[(b"content-location",b"/b")],"/b")
def test_remove():
    assert "content-location" not in content_location_remove(Response(headers={"Content-Location":"/b"})).headers
