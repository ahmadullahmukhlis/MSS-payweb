import httpx
import pytest
from pyweb.deployment_health_probes import check_endpoint_streamed,inspect_health_response

HEADERS={"cache-control":"no-store","content-type":"application/json"}
def client_for(status,body,headers=None):
    def handler(request):
        assert request.headers["accept-encoding"]=="identity"
        return httpx.Response(status,content=body,headers={**HEADERS,**(headers or {})})
    return httpx.Client(base_url="https://example.test",transport=httpx.MockTransport(handler))

def test_status_and_strict_json():
    with client_for(503,b'{"status":"unavailable","checks":{"db":"unavailable"}}') as c:
        assert check_endpoint_streamed(c,"/health/ready",detailed=True)["status"]=="unavailable"
    with client_for(200,b'{"status":"ok","status":"ok"}') as c:
        with pytest.raises(ValueError):check_endpoint_streamed(c,"/health/live")
    with pytest.raises(ValueError):
        inspect_health_response(httpx.Response(200,content=b'{"status":"ok","status":"ok"}',headers=HEADERS))

@pytest.mark.parametrize("headers",[{"content-length":"99999"},{"content-length":"1"},
    {"transfer-encoding":"chunked","content-length":"15"},{"content-encoding":"identity, identity"}])
def test_response_framing(headers):
    with client_for(200,b'{"status":"ok"}',headers) as c:
        with pytest.raises(ValueError):check_endpoint_streamed(c,"/health/live")

def test_chunk_budget_and_cleanup():
    class Stream(httpx.SyncByteStream):
        closed=False
        def __iter__(self):
            yield b'{"status":'
            yield b'"ok"}'
        def close(self):self.closed=True
    stream=Stream()
    with httpx.Client(base_url="https://example.test",transport=httpx.MockTransport(
            lambda r:httpx.Response(200,stream=stream,headers=HEADERS))) as c:
        with pytest.raises(ValueError):check_endpoint_streamed(c,"/health/live",max_chunks=1)
    assert stream.closed

def test_redirect_and_response_budget():
    with client_for(302,b'{"status":"ok"}',{"location":"https://other.test"}) as c:
        with pytest.raises(ValueError):check_endpoint_streamed(c,"/health/live")
    with client_for(200,b'{"status":"ok"}') as c:
        with pytest.raises(ValueError):check_endpoint_streamed(c,"/health/live",max_bytes=2)
