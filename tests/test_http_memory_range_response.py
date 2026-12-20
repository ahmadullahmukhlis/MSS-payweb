import pytest
from pyweb.http_memory_range_response import bytes_response
from pyweb.http_conditional import strong_etag
DATA = b"abcdef"

def test_full_body():
    assert bytes_response(DATA).body == DATA

def test_head_metadata():
    r=bytes_response(DATA, method='HEAD')
    assert r.body == b'' and r.headers['content-length']=='6'

def test_partial_body():
    r=bytes_response(DATA, headers={'Range':'bytes=1-3'})
    assert r.status_code==206 and r.body==b'bcd'

def test_suffix_range():
    assert bytes_response(DATA, headers={'Range':'bytes=-2'}).body==b'ef'

def test_unsatisfiable():
    r=bytes_response(DATA, headers={'Range':'bytes=9-'})
    assert r.status_code==416 and r.headers['content-range']=='bytes */6'

def test_conditional_precedence():
    assert bytes_response(DATA, headers={'If-None-Match':strong_etag(DATA),'Range':'bytes=1-2'}).status_code==304

def test_if_range_mismatch():
    assert bytes_response(DATA, headers={'If-Range':'"old"','Range':'bytes=1-2'}).body==DATA

def test_if_range_match():
    assert bytes_response(DATA, headers={'If-Range':strong_etag(DATA),'Range':'bytes=1-2'}).status_code==206

def test_size_limit():
    with pytest.raises(ValueError): bytes_response(DATA, maximum=2)

def test_head_ignores_range():
    assert bytes_response(DATA, method='HEAD',headers={'Range':'bytes=1-2'}).status_code==200
