import httpx
import pytest
from pyweb.http_client import ServiceHttp

class Body(httpx.SyncByteStream):
    def __init__(self,parts):
        self.parts=parts
        self.reads=0
        self.closed=False
    def __iter__(self):
        for part in self.parts:
            self.reads+=1
            yield part
    def close(self):self.closed=True

@pytest.mark.parametrize("headers",[
    [("content-length","3"),("content-length","3")],
    {"content-length":"3","transfer-encoding":"chunked"},
    [("content-encoding","identity"),("content-encoding","identity")],
])
def test_invalid_framing_before_read(headers):
    body=Body([b"abc"])
    with httpx.Client(transport=httpx.MockTransport(
            lambda r:httpx.Response(200,headers=headers,stream=body))) as http:
        with pytest.raises(ValueError):
            ServiceHttp("https://example.test",client=http).get_bytes("/file")
    assert body.reads==0 and body.closed

@pytest.mark.parametrize("parts,length",[
    ([b"ab"],3),([b"abcd"],3),
])
def test_length_reconciled(parts,length):
    body=Body(parts)
    with httpx.Client(transport=httpx.MockTransport(
            lambda r:httpx.Response(200,headers={"content-length":str(length)},stream=body))) as http:
        with pytest.raises(ValueError,match="length"):
            ServiceHttp("https://example.test",client=http).get_bytes("/file")
    assert body.closed

def test_chunks_and_early_exit():
    body=Body([b"a",b"b"])
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,stream=body))) as http:
        with pytest.raises(ValueError,match="budget"):
            ServiceHttp("https://example.test",client=http).get_bytes("/file",max_chunks=1)
    assert body.closed
    body=Body([b"a",b"b"])
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,stream=body))) as http:
        with ServiceHttp("https://example.test",client=http).stream("/file") as (_,chunks):
            assert next(chunks)==b"a"
        with pytest.raises(StopIteration):next(chunks)
    assert body.closed

def test_buffered_mock_and_empty_response():
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,content=b"abc"))) as http:
        assert ServiceHttp("https://example.test",client=http).get_bytes("/file",max_bytes=3)==b"abc"
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,content=b""))) as http:
        assert ServiceHttp("https://example.test",client=http).get_bytes("/file",max_bytes=0)==b""
