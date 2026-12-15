import httpx
from pyweb.http_client import ServiceHttp

def test_head_and_options_use_trusted_transport():
    calls=[]
    def handler(request):
        calls.append((request.method,str(request.url),request.headers["authorization"]))
        return httpx.Response(204,headers={"Allow":"GET, HEAD, OPTIONS"})
    with httpx.Client(transport=httpx.MockTransport(handler)) as transport:
        client=ServiceHttp("https://service.example",client=transport).with_token("test")
        assert client.head("/health").status_code==204
        assert client.options("/health").headers["Allow"]=="GET, HEAD, OPTIONS"
    assert calls==[("HEAD","https://service.example/health","Bearer test"),("OPTIONS","https://service.example/health","Bearer test")]
