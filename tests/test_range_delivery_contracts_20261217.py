import pytest
from pyweb import http_range as m
from io import BytesIO

def test_validate_span():
    assert m.validate_span(m.ByteRange(0,1),2).length==2

def test_parse_bounded_range():
    with pytest.raises(ValueError):
        m.parse_bounded_range("bytes=0-9",10,5)

def test_range_intersection():
    assert m.range_intersection(m.ByteRange(0,4),m.ByteRange(3,6))==m.ByteRange(3,4)

def test_range_contains():
    assert m.range_contains(m.ByteRange(2,3),3)

def test_split_range():
    assert list(m.split_range(m.ByteRange(0,4),2))==[m.ByteRange(0,1),m.ByteRange(2,3),m.ByteRange(4,4)]

def test_parse_content_range():
    assert m.parse_content_range("bytes 1-3/10")== (m.ByteRange(1,3),10)

def test_range_request_header():
    assert m.range_request_header(m.ByteRange(2,4))=="bytes=2-4"

def test_remaining_range():
    assert m.remaining_range(10,7)==m.ByteRange(7,9)

def test_read_exact_range():
    assert m.read_exact_range(BytesIO(b"abcdef"),m.ByteRange(1,3))==b"bcd"

def test_download_headers():
    assert m.download_headers(8,"a.txt",m.ByteRange(1,2))["Content-Length"]=="2"
