import pytest
from pyweb.http_conditional import *
STAMP=datetime(2025,1,1,tzinfo=timezone.utc)

def test_strong_etag():
    assert strong_etag(b'a').startswith('"')

def test_weak_etag():
    assert weak_etag(b'a') == 'W/'+strong_etag(b'a')

def test_http_date():
    assert http_date(STAMP) == 'Wed, 01 Jan 2025 00:00:00 GMT'
    with pytest.raises((ValueError, TypeError)):
        http_date(datetime(2025,1,1))

def test_parse_http_date():
    assert parse_http_date('bad') is None

def test_parse_etags():
    assert parse_etags('"a", W/"b"') == ('"a"','W/"b"')
    with pytest.raises((ValueError, TypeError)):
        parse_etags('bad')

def test_strong_match():
    assert not strong_match('W/"a"','W/"a"')

def test_weak_match():
    assert weak_match('W/"a"','"a"')

def test_if_match():
    assert if_match('*','"a"') and not if_match('*',None)

def test_if_none_match():
    assert not if_none_match('W/"a"','"a"')

def test_if_modified_since():
    assert not if_modified_since(http_date(STAMP),STAMP)

def test_if_unmodified_since():
    assert if_unmodified_since(http_date(STAMP),STAMP)

def test_conditional_status():
    assert conditional_status('GET',{'If-None-Match':'"a"'},'"a"') == 304 and conditional_status('PUT',{'If-None-Match':'"a"'},'"a"') == 412
