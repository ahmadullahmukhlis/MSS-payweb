import httpx
from pyweb.http_client import ServiceHttp

def test_without_auth_removes_fluent_credentials_only():
    seen=[]
    def handler(request):
        seen.append(request.headers)
        return httpx.Response(200)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        original=ServiceHttp("https://example.test",client=client).with_token("secret").with_headers({"X-App":"test"})
        original.without_auth().get("/data")
        original.get("/data")
    assert "authorization" not in seen[0]
    assert seen[0]["x-app"]=="test"
    assert seen[1]["authorization"]=="Bearer secret"
