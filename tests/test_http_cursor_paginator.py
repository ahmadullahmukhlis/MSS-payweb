import json
import httpx
import pytest
from pyweb.http_client import ServiceHttp
from pyweb.http_cursor_paginator import CursorPolicy, cursor_pages, cursor_items


def response(value, status=200, media="application/json"):
    raw = json.dumps(value).encode()
    return httpx.Response(status, headers={"Content-Type": media}, stream=httpx.ByteStream(raw))


def test_cursor_pages_lazy_and_safe():
    seen = []
    def handler(request):
        seen.append(request)
        assert request.url.host == "example.test"
        assert request.url.params.get_list("tag") == ["a", "b"]
        assert request.headers["authorization"] == "Bearer token"
        if len(seen) == 1:
            return response({"data": [1], "next_cursor": "a/?&="})
        assert request.url.params["cursor"] == "a/?&="
        return response({"data": [2], "next_cursor": None})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service = ServiceHttp("https://example.test", client=client).with_token("token")
        pages = cursor_pages(service, "/items", params=[("tag","a"),("tag","b")])
        assert not seen
        assert next(pages).items == (1,)
        assert len(seen) == 1
        assert next(pages).items == (2,)
        with pytest.raises(StopIteration):
            next(pages)


@pytest.mark.parametrize("policy,match", [
    (CursorPolicy(max_pages=1), "page budget"),
    (CursorPolicy(max_items=1), "item budget"),
    (CursorPolicy(max_cursor_bytes=1), "Invalid cursor"),
])
def test_limits(policy, match):
    def handler(request):
        return response({"data": [1, 2], "next_cursor": "ab"})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service = ServiceHttp("https://example.test", client=client)
        with pytest.raises(ValueError, match=match):
            list(cursor_items(service, "/items", policy=policy))


def test_cycle_and_initial_cursor():
    with httpx.Client(transport=httpx.MockTransport(
        lambda r: response({"data": [], "next_cursor": "again"})
    )) as client:
        with pytest.raises(ValueError, match="cycle"):
            list(cursor_items(ServiceHttp("https://example.test", client=client),
                              "/items", initial_cursor="again"))


def test_custom_fields():
    with httpx.Client(transport=httpx.MockTransport(
        lambda r: response({"results": [1, 2], "after": None})
    )) as client:
        service = ServiceHttp("https://example.test", client=client)
        assert list(cursor_items(service, "/items", policy=CursorPolicy(
            items_field="results", next_field="after", parameter="after"))) == [1, 2]


def test_no_redirect_or_retry():
    seen = []
    def handler(request):
        seen.append(request)
        return httpx.Response(302, headers={"Location":"https://other.test/"}, stream=httpx.ByteStream(b""))
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service = ServiceHttp("https://example.test", client=client).retry(3)
        with pytest.raises(httpx.HTTPStatusError):
            list(cursor_items(service, "/items"))
    assert len(seen) == 1


def test_wire_limits_and_media():
    with httpx.Client(transport=httpx.MockTransport(
        lambda r: response({"data": [], "next_cursor": None}, media="text/html")
    )) as client:
        with pytest.raises(ValueError, match="JSON page"):
            list(cursor_items(ServiceHttp("https://example.test", client=client), "/items"))
    with httpx.Client(transport=httpx.MockTransport(
        lambda r: response({"data": [], "next_cursor": None})
    )) as client:
        with pytest.raises(ValueError):
            list(cursor_items(ServiceHttp("https://example.test", client=client),
                              "/items", policy=CursorPolicy(max_page_bytes=4)))
