import httpx
from pyweb.http_client import ServiceHttp

def test_without_headers_is_case_insensitive_and_immutable():
    seen=[]
    def handler(request):
        seen.append(request.headers)
        return httpx.Response(200)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        original=ServiceHttp("https://example.test",client=client).with_headers({"X-Trace":"trace","X-App":"app"})
        original.without_headers("x-TRACE").get("/data")
        original.get("/data")
    assert "x-trace" not in seen[0]
    assert seen[0]["x-app"]=="app"
    assert seen[1]["x-trace"]=="trace"
