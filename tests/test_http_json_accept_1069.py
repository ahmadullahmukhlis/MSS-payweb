import httpx
from pyweb.http_client import ServiceHttp

def test_accept_json_preserves_original_headers():
    seen=[]
    def handler(request):
        seen.append(request.headers)
        return httpx.Response(200,json={"ok":True})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        original=ServiceHttp("https://example.test",client=client).with_headers({"X-Client":"test"})
        variant=original.accept_json()
        assert variant.get("/data").json()=={"ok":True}
        original.get("/data")
    assert seen[0]["accept"]=="application/json"
    assert seen[1]["accept"]!="application/json"
    assert seen[0]["x-client"]==seen[1]["x-client"]=="test"
