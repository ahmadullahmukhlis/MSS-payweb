import asyncio
import pytest
from pyweb.http_request_size_limit import read_checked_body

def test_reject_early():
    calls=[]
    async def receive():
        calls.append(1)
        if len(calls)>1:raise AssertionError("Consumed more than declared")
        return {"type":"http.request","body":b"ab","more_body":True}
    with pytest.raises(ValueError,match="Content-Length"):
        asyncio.run(read_checked_body({"headers":[(b"content-length",b"1")]},receive,max_bytes=100))
    assert calls==[1]

def test_exact_length():
    rows=iter([{"type":"http.request","body":b"a","more_body":True},{"type":"http.request","body":b"b","more_body":False}])
    async def receive():return next(rows)
    assert asyncio.run(read_checked_body({"headers":[(b"content-length",b"2")]},receive,max_bytes=100))==b"ab"
