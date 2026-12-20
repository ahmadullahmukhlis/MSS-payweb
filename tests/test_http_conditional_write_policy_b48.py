import pytest
from fastapi import HTTPException
from pyweb.http_conditional_write_policy import require_if_match as match
def status(header,current='"v2"',**kw):
    with pytest.raises(HTTPException) as e:match(header,current,**kw)
    return e.value.status_code

def test_exact():
    assert match('"v2"','"v2"') is None

def test_list():
    assert match('"v1", "v2"','"v2"') is None

def test_comma_tag():
    assert match('"a,b", "v2"','"a,b"') is None

def test_weak():
    assert status('W/"v2"')==412

def test_missing():
    assert status(None)==428

def test_wildcard():
    assert match('*','"v2"') is None

def test_wildcard_disabled():
    assert status('*',allow_wildcard=False)==412

def test_malformed():
    assert status('"v2",bad')==400

def test_trailing_comma():
    assert status('"v2",')==400

def test_bad_current():
    with pytest.raises(ValueError):match('*','"a'+chr(10)+'b"')
