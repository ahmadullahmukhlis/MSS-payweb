import httpx
import pytest
from pyweb.http_client import ServiceHttp, _retry_after_seconds


def test_delta_seconds():
    assert _retry_after_seconds("3") == 3
    assert _retry_after_seconds("-1") is None


def test_http_date():
    assert _retry_after_seconds("Wed, 21 Oct 2015 07:28:00 GMT") == 0
    assert _retry_after_seconds("bad") is None


@pytest.mark.parametrize("hint,limit,calls", [("2", 3, 2), ("4", 3, 1)])
def test_retry_after_budget(monkeypatch, hint, limit, calls):
    delays, requests = [], []
    monkeypatch.setattr("pyweb.http_client.time.sleep", delays.append)
    def handler(request):
        requests.append(request)
        return httpx.Response(429, headers={"Retry-After":hint}) if len(requests)==1 else httpx.Response(200)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = ServiceHttp("https://example.com", client=client).retry(delay=0).respect_retry_after(limit).get("/")
    assert len(requests) == calls
    assert result.status_code == (200 if calls==2 else 429)
    assert delays == ([2] if calls==2 else [])


def test_custom_status_and_opt_out(monkeypatch):
    delays, requests = [], []
    monkeypatch.setattr("pyweb.http_client.time.sleep", delays.append)
    def handler(request):
        requests.append(request)
        return httpx.Response(500, headers={"Retry-After":"100"}) if len(requests)==1 else httpx.Response(200)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service = ServiceHttp("https://example.com", client=client).retry(delay=0).retry_on_statuses(500).respect_retry_after(1).without_retry_after()
        assert service.get("/").status_code == 200
    assert delays == [0]


def test_unsafe_methods_not_retried():
    requests = []
    def handler(request):
        requests.append(request)
        return httpx.Response(503)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service = ServiceHttp("https://example.com", client=client).retry().respect_retry_after()
        assert service.post("/").status_code == 503
        with pytest.raises(ValueError):
            service.retry_on_statuses(200)
    assert len(requests) == 1
