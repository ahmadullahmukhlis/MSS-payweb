import httpx
import pytest
from pyweb.http_content_range_contract import *
def test_headers():
    assert content_range_from_headers([(b"content-range",b"bytes 0-1/3")])==ContentRange(0,1,3)
def test_partial_headers():
    assert partial_response_headers(ContentRange(0,1,3))["Content-Length"]=="2"
def test_response():
    assert partial_response(b"ab",ContentRange(0,1,3)).status_code==206
    with pytest.raises(ValueError):partial_response(b"a",ContentRange(0,1,3))
def test_unsatisfied():
    assert range_unsatisfied_response(3).headers["content-range"]=="bytes */3"
def test_validate():
    r=httpx.Response(206,content=b"ab",headers={"Content-Range":"bytes 0-1/3"})
    assert validate_partial_response(r,offset=0)==ContentRange(0,1,3)
    with pytest.raises(ValueError):validate_partial_response(r,offset=1)
