import pytest
from pyweb import http_conditional_write_policy as m
from fastapi import HTTPException

def test_validate_strong_etag():
    with pytest.raises(ValueError):m.validate_strong_etag('W/"a"')

def test_parse_if_match():
    assert m.parse_if_match('"a,b", W/"c"')==('"a,b"','W/"c"')

def test_strong_match():
    assert m.strong_match('"a"','"a"')

def test_if_match_satisfied():
    assert not m.if_match_satisfied('W/"a"','"a"')

def test_precondition_status():
    assert m.precondition_status("*",None)==412

def test_require_strict_if_match():
    with pytest.raises(HTTPException) as e:m.require_strict_if_match('"b"','"a"')
    assert e.value.status_code==412

def test_if_none_match_satisfied():
    assert not m.if_none_match_satisfied('W/"a"','"a"')

def test_require_if_none_match():
    assert m.require_if_none_match("*",None)

def test_etag_for_bytes():
    assert len(m.etag_for_bytes(b"a"))==66

def test_conditional_write_report():
    assert m.conditional_write_report(None,'"a"')=={"allowed":False,"status":428,"exists":True}
