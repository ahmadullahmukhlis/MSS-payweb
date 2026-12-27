import asyncio
import pytest
from pyweb.http_request_size_limit import collect_body

def test_short_body():
    async def receive():return {"type":"http.request","body":b"a","more_body":False}
    with pytest.raises(ValueError,match="Content-Length"):
        asyncio.run(collect_body(receive,max_bytes=10,expected_length=2))
    assert asyncio.run(collect_body(receive,max_bytes=10,expected_length=1))==b"a"
