import pytest
from pyweb import http_correlation_context as m
from contextvars import copy_context

def test_validate_request_id():
    with pytest.raises(ValueError):m.validate_request_id("bad\n")

def test_new_request_id():
    assert len(m.new_request_id())==32

def test_incoming_request_id():
    assert m.incoming_request_id([(b"x-request-id",b"a"),(b"x-request-id",b"b")]) is None

def test_select_request_id():
    assert m.select_request_id([(b"x-request-id",b"a")],trust_incoming=True)=="a"

def test_current_request_id():
    assert m.current_request_id() is None

def test_correlation_scope():
    with m.correlation_scope("a"):
        assert m.current_request_id()=="a"
    assert m.current_request_id() is None

def test_correlation_headers():
    with m.correlation_scope("a"):
        assert m.correlation_headers([(b"X-Request-ID",b"old")])==[(b"x-request-id",b"a")]

def test_require_request_id():
    with pytest.raises(LookupError):m.require_request_id()

def test_run_correlated():
    assert m.run_correlated(m.current_request_id,correlation_id="a")=="a"

def test_run_correlated_async():
    import asyncio
    async def callback():return m.current_request_id()
    assert asyncio.run(m.run_correlated_async(callback,correlation_id="a"))=="a"
