import asyncio
import pytest
from pyweb.http_content_length_policy import collect_framed_body

def test_reject_overflow_before_next_receive():
    calls=[]
    async def receive():
        calls.append(1)
        if len(calls)>1:raise AssertionError("read after declared length exceeded")
        return {"type":"http.request","body":b"abc","more_body":True}
    with pytest.raises(ValueError):
        asyncio.run(collect_framed_body({"headers":[(b"content-length",b"2")]},receive))
    assert len(calls)==1

def test_valid_chunk_sequence():
    messages=iter([{"type":"http.request","body":b"a","more_body":True},
                   {"type":"http.request","body":b"b","more_body":False}])
    async def receive():return next(messages)
    assert asyncio.run(collect_framed_body({"headers":[(b"content-length",b"2")]},receive))==b"ab"
