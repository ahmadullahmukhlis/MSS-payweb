from types import SimpleNamespace
import pytest
from pyweb import core_router_redirect_named as m


def request_for(path):
    return SimpleNamespace(app=SimpleNamespace(url_path_for=lambda *a, **kw: path))


@pytest.mark.parametrize("path", ["//external.example", "/%2fexternal.example", "/%5cfoo"])
def test_default_redirect_rejects_unsafe_location(path):
    with pytest.raises(ValueError):
        m.redirect_to(request_for(path), "item")


def test_default_redirect_rejects_float_status():
    with pytest.raises(ValueError):
        m.redirect_to(request_for("/items/1"), "item", status=303.0)


def test_default_redirect_is_private_and_validates_parameters():
    assert m.redirect_to(request_for("/items/1"), "item").headers["cache-control"] == "no-store"
    with pytest.raises(ValueError):
        m.redirect_to(request_for("/items/1"), "item", parameters=[])


@pytest.mark.parametrize("path", ["/item?injected=1", "/item#injected", "/%ff", "/"+"a"*8192])
def test_named_path_rejects_ambiguous_or_invalid_location(path):
    with pytest.raises(ValueError):
        m.redirect_named_path(request_for(path), "item")


@pytest.mark.parametrize("query", [[], "", False, {"a": "\ud800"}, {"x"*1001: "a"}])
def test_query_rejects_invalid_input(query):
    with pytest.raises(ValueError):
        m.redirect_named_query(request_for("/item"), "item", query=query)


def test_query_and_fragment_limits():
    assert m.redirect_named_query(request_for("/item"), "item", query={"a": "x y"}).headers["location"] == "/item?a=x+y"
    with pytest.raises(ValueError):
        m.redirect_fragment("/"+"a"*8100, "é"*100)
    with pytest.raises(ValueError):
        m.redirect_fragment("/item", "\ud800")
