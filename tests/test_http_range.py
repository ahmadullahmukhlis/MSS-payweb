import pytest
from pyweb.http_range import *
from io import BytesIO

def test_parse_range():
    assert parse_range('bytes=-2',5) == ByteRange(3,4)

def test_content_range():
    assert content_range(ByteRange(1,2),5) == 'bytes 1-2/5'

def test_unsatisfied_range():
    assert unsatisfied_range(5) == 'bytes */5'

def test_range_headers():
    assert range_headers(ByteRange(1,2),5)['Content-Length']=='2'

def test_full_headers():
    assert full_headers(0)['Content-Length']=='0'

def test_slice_bytes():
    assert slice_bytes(b'abc',ByteRange(1,2))==b'bc'

def test_stream_range():
    assert list(stream_range(BytesIO(b'abcd'),ByteRange(1,3),2))==[b'bc',b'd']

def test_disposition():
    assert disposition('a.txt').startswith('attachment;')

def test_if_range_matches():
    assert not if_range_matches('W/"a"','W/"a"')

def test_range_decision():
    assert range_decision('bytes=9-',5)==(416,None)

def test_content_length_matches():
    assert content_length_matches({'Content-Length':'5'},5)

def test_head_metadata():
    assert head_metadata({'Trailer':'x','Content-Length':'1'})=={'Content-Length':'1'}
