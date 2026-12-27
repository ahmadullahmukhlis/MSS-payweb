from threading import Barrier
import httpx
import pytest
from pyweb.http_client import ServiceHttp

def test_pool_runs_concurrently_and_preserves_order_and_headers():
    barrier = Barrier(2)
    def handler(request):
        assert request.headers["X-Request-ID"] == "pool-test"
        barrier.wait(timeout=3)
        return httpx.Response(200, text=request.url.path)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service = ServiceHttp("https://example.test", client=client).with_request_id("pool-test")
        assert [r.text for r in service.get_pool(["/b", "/a"], workers=2)] == ["/b", "/a"]

@pytest.mark.parametrize("paths,options", [
    (["/ok", "//bad"], {}),
    (["/one", "/two"], {"maximum": 1}),
    (["/ok"], {"workers": 0}),
    (["/ok"], {"workers": True}),
    ("/ok", {}),
])
def test_invalid_pool_never_dispatches(paths, options):
    def handler(request):
        pytest.fail("Unexpected network request")
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service = ServiceHttp("https://example.test", client=client)
        with pytest.raises(ValueError):
            service.get_pool(paths, **options)
        assert service.get_pool([]) == ()

def test_pool_propagates_transport_failure():
    def handler(request):
        raise httpx.ConnectError("offline", request=request)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(httpx.ConnectError):
            ServiceHttp("https://example.test", client=client).get_pool(["/failure"])
