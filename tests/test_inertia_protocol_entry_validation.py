import pytest
from starlette.requests import Request
from pyweb.inertia import Inertia


def request(*headers):
    return Request({"type": "http", "method": "GET", "path": "/",
                    "query_string": b"", "scheme": "http",
                    "server": ("localhost", 80), "headers": list(headers)})


def test_duplicate_error_bag_rejected():
    req = request((b"x-inertia", b"true"), (b"x-inertia-error-bag", b"a"),
                  (b"x-inertia-error-bag", b"b"))
    assert Inertia().render(req, "Home").status_code == 400


def test_invalid_scroll_intent_rejected():
    req = request((b"x-inertia", b"true"),
                  (b"x-inertia-infinite-scroll-merge-intent", b"invalid"))
    assert Inertia().render(req, "Home").status_code == 400


def test_ambiguous_location_is_not_inertia():
    req = request((b"x-inertia", b"true"), (b"x-inertia", b"true"))
    assert Inertia().location(req, "/home").status_code == 302


@pytest.mark.parametrize("value", [b"a\x00", b"a" * 8193])
def test_partial_selection_rejects_invalid_header(value):
    req = request((b"x-inertia", b"true"),
                  (b"x-inertia-partial-component", b"Home"),
                  (b"x-inertia-partial-data", value))
    with pytest.raises(ValueError):
        Inertia().partial_selection(req, "Home")


def test_partial_selection_rejects_invalid_component():
    with pytest.raises(ValueError):
        Inertia().partial_selection(request(), "../Home")
