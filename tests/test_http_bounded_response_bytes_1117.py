import httpx
import pytest
from pyweb.http_client import ServiceHttp

def test_bounded_download():
    def handler(request):
        return httpx.Response(200,stream=httpx.ByteStream(b"abc"),headers={"Content-Length":"3"})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service=ServiceHttp("https://example.test",client=client)
        assert service.get_bytes("/file",max_bytes=3)==b"abc"
        with pytest.raises(ValueError):service.get_bytes("/file",max_bytes=2)
