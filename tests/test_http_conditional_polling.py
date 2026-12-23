import httpx
import pytest
from pyweb.http_client import ServiceHttp
from pyweb.http_conditional_polling import ConditionalPoller


def test_changes_and_304():
    seen = []
    def handle(request):
        seen.append(request)
        assert request.url.params.get_list("tag") == ["a", "b"]
        if len(seen) == 1:
            assert "if-none-match" not in request.headers
            return httpx.Response(200, headers={"ETag": 'W/"one"'}, stream=httpx.ByteStream(b"a"))
        assert request.headers["if-none-match"] == 'W/"one"'
        if len(seen) == 2:
            return httpx.Response(304, headers={"ETag": '"one"'}, stream=httpx.ByteStream(b""))
        return httpx.Response(200, headers={"ETag": '"two"'}, stream=httpx.ByteStream(b"b"))
    sleeps = []
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        p = ConditionalPoller(ServiceHttp("https://example.test", client=client),
                              "/status", params=[("tag","a"),("tag","b")])
        assert [s.body for s in p.changes(attempts=3, interval=2, sleep=sleeps.append)] == [b"a", b"b"]
        assert sleeps == [2, 2]
        p.reset()
        assert p.snapshot is None


@pytest.mark.parametrize("status,headers,body", [
    (304, {}, b""), (200, {}, b"a"), (200, {"ETag":"*"}, b"a"),
    (200, {"ETag":'"a"'}, b"too long"),
    (200, {"ETag":'"a"', "Content-Length":"2"}, b"a"),
])
def test_invalid_response(status, headers, body):
    with httpx.Client(transport=httpx.MockTransport(
        lambda r: httpx.Response(status, headers=headers, stream=httpx.ByteStream(body))
    )) as client:
        p = ConditionalPoller(ServiceHttp("https://example.test", client=client),
                              "/status", max_bytes=3)
        with pytest.raises(ValueError):
            p.poll()
        assert p.snapshot is None


@pytest.mark.parametrize("status", [302, 503])
def test_no_redirects_or_retries(status):
    seen = []
    def handle(request):
        seen.append(request)
        return httpx.Response(status, headers={"Location":"https://other.test/"}, stream=httpx.ByteStream(b""))
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        p = ConditionalPoller(ServiceHttp("https://example.test", client=client).retry(3), "/status")
        with pytest.raises(httpx.HTTPStatusError):
            p.poll()
    assert len(seen) == 1


def test_no_cross_instance_state():
    with httpx.Client(transport=httpx.MockTransport(
        lambda r: httpx.Response(200, headers={"ETag":'"a"'}, stream=httpx.ByteStream(b"a"))
    )) as client:
        service = ServiceHttp("https://example.test", client=client)
        a, b = ConditionalPoller(service, "/a"), ConditionalPoller(service, "/b")
        a.poll()
        assert b.snapshot is None
