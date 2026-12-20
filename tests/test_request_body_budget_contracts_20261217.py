import pytest
from pyweb import http_request_size_limit as m
import asyncio
def run(coro):return asyncio.run(coro)
def receiver(messages):
    iterator=iter(messages)
    async def receive():return next(iterator)
    return receive

def test_validate_body_budget():
    with pytest.raises(ValueError):
        m.validate_body_budget(False)

def test_content_length():
    with pytest.raises(ValueError):
        m.content_length([(b"content-length",b"1"),(b"content-length",b"2")])

def test_declared_body_fits():
    assert not m.declared_body_fits([(b"content-length",b"3")],2)

def test_remaining_body_bytes():
    assert m.remaining_body_bytes(2,5)==3

def test_body_budget_report():
    assert m.body_budget_report(b"abc",2)["fits"] is False

def test_collect_body():
    assert run(m.collect_body(receiver([{"type":"http.request","body":b"a","more_body":True},{"type":"http.request","body":b"b"}]),max_bytes=2))==b"ab"

def test_replay_body():
    assert run(m.replay_body(b"x",receiver([]))())["body"]==b"x"

def test_require_body_length():
    with pytest.raises(ValueError):
        m.require_body_length(b"a",[(b"content-length",b"2")])

def test_read_checked_body():
    assert run(m.read_checked_body({"headers":[]},receiver([{"type":"http.disconnect"}]),max_bytes=10)) is None

def test_StrictRequestSizeLimit():
    async def app(scope,receive,send):return await receive()
    assert run(m.StrictRequestSizeLimit(app)({"type":"http","headers":[]},receiver([{"type":"http.request","body":b"abc"}]),None))["body"]==b"abc"
