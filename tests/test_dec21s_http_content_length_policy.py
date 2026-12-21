import asyncio
import pytest
from starlette.responses import Response
from pyweb import http_content_length_policy as h
S={"headers":[(b"content-length",b"3")]}
def test_scope(): assert h.framing_from_scope(S)=={"length":3,"chunked":False}
def test_budget():
    assert h.body_budget(b"abc",maximum=3)==3
    with pytest.raises(ValueError): h.body_budget(b"abc",maximum=2)
def test_body():
    assert h.framing_body(S,b"abc")==b"abc"
    with pytest.raises(ValueError): h.framing_body(S,b"a")
def test_headers(): assert h.framing_headers(3)=={"Content-Length":"3"}
def test_apply(): assert h.apply_body_length(Response(b"abc"),b"abc").headers["content-length"]=="3"
def test_progress(): assert h.body_progress(3,1)=={"declared":3,"received":1,"remaining":2,"complete":False}
def receiver(rows):
    async def get(): return next(rows)
    return get
def test_collect():
    assert asyncio.run(h.collect_asgi_body(receiver(iter([{"type":"http.request","body":b"a","more_body":True},{"type":"http.request","body":b"bc"}]))))==b"abc"
def test_framed():
    with pytest.raises(ValueError): asyncio.run(h.collect_framed_body(S,receiver(iter([{"type":"http.request","body":b"a"}]))))
def test_empty():
    assert h.require_empty_body({"headers":[]},b"")==b""
    with pytest.raises(ValueError): h.require_empty_body(S,b"abc")
def test_report(): assert not h.framing_report(S,b"a")["matches"]
