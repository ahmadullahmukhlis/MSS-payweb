import pytest
from fastapi import HTTPException
from starlette.responses import Response
from pyweb import http_conditional as h
def test_etag(): assert h.etag_for_response(Response(b"x")).headers["etag"]==h.strong_etag(b"x")
def test_headers(): assert h.conditional_headers({"If-Match":"*","Accept":"x"})=={"if-match":"*"}
def test_scope(): assert h.conditional_scope({"headers":[(b"if-match",b"*")]})=={"if-match":"*"}
def test_report(): assert h.conditional_report("GET",{"If-None-Match":"*"},'"x"')["not_modified"]
def test_require():
    with pytest.raises(HTTPException) as e: h.conditional_require("PUT",{"If-Match":'"y"'},'"x"')
    assert e.value.status_code==412
def test_write():
    with pytest.raises(HTTPException) as e: h.require_write_precondition("PUT",{},'"x"')
    assert e.value.status_code==428
def test_response(): assert h.conditional_response(b"x","GET",{"If-None-Match":"*"}).status_code==304
def test_range(): assert h.if_range_matches('"x"','"x"') and not h.if_range_matches('W/"x"','"x"')
def test_validators(): assert h.validator_headers('"x"')=={"ETag":'"x"'}
def test_apply(): assert h.apply_validators(Response(),'"x"').headers["etag"]=='"x"'
