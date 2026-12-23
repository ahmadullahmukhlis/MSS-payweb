import pytest
from pyweb.http_multipart_byte_ranges import *
DATA=b"0123456789"*100
def test_limits():
    assert multi_range_limits(maximum_ranges=2)[0]==2
def test_parse():
    assert multi_range_parse("bytes=0-1,-2",10)==(ByteRange(0,1),ByteRange(8,9))
    with pytest.raises(ValueError): multi_range_parse("bytes=0-1,invalid",10)
def test_merge():
    assert multi_range_merge([ByteRange(0,2),ByteRange(2,4)],10)==(ByteRange(0,4),)
def test_plan():
    assert multi_range_plan("bytes=0-1,8-9",10)["bytes"]==4
def test_media():
    with pytest.raises(ValueError): multi_range_media_type("text/plain\r\nx: a")
def test_boundary():
    assert multi_range_boundary(DATA).encode() not in DATA
def test_part():
    assert b"Content-Range: bytes 0-1/1000" in multi_range_part(DATA,ByteRange(0,1),"boundary","text/plain")
def test_body():
    body,kind=multi_range_body(DATA,[ByteRange(0,1),ByteRange(8,9)],"text/plain")
    assert b"Content-Range: bytes 8-9/1000" in body and kind.startswith("multipart/byteranges")
def test_response():
    r=multi_range_response(DATA,range_header="bytes=0-1,8-9")
    assert r.status_code==206 and r.headers["content-type"].startswith("multipart/byteranges")
    assert multi_range_response(DATA,range_header="bytes=10000-10001").status_code==416
    assert multi_range_response(DATA,range_header="bytes=0-1",method="HEAD").body==b""
    assert multi_range_response(DATA,range_header="bytes=0-1",if_range='"wrong"').status_code==200
def test_authorized():
    with pytest.raises(PermissionError): multi_range_authorized(lambda _:DATA,"r",actor="u",authorize=lambda *a:False)
    assert multi_range_authorized(lambda _:DATA,"r",actor="u",authorize=lambda *a:True).status_code==200
