import pytest
from pyweb import http_range_suffix as h
def test_headers():
    assert h.range_from_headers(["bytes=1-2"],4)==(1,2)
    with pytest.raises(ValueError): h.range_from_headers(["bytes=0-1","bytes=2-3"],4)
def test_scope(): assert h.range_from_scope({"headers":[(b"range",b"bytes=-2")]},4)==(2,3)
def test_response_headers(): assert h.range_response_headers("bytes=0-1",4)["Content-Length"]=="2"
def test_unsatisfied(): assert h.unsatisfied_response(4).status_code==416
def test_partial():
    response=h.partial_bytes_response(b"abcd","bytes=1-2")
    assert response.body==b"bc" and response.status_code==206
def test_file(tmp_path):
    p=tmp_path/"a";p.write_bytes(b"abcd");assert h.range_file_bytes(p,"bytes=-2")==b"cd"
def test_plan(): assert h.range_request_plan("bytes=5-",4)["status"]==416
def test_offset(): assert h.range_offset_length("bytes=1-2",4)==(1,2)
def test_complete(): assert h.range_is_complete("bytes=0-",4)
def test_matches():
    assert h.range_matches_request("bytes=1-2","bytes 1-2/4",b"bc",4)==b"bc"
    with pytest.raises(ValueError): h.range_matches_request("bytes=1-2","bytes 0-1/4",b"ab",4)
