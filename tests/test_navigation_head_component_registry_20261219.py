import pytest
from pyweb import inertia_navigation_head as m
from types import SimpleNamespace
from starlette.requests import Request
def request():return Request({"type":"http","method":"GET","path":"/","headers":[(b"x-inertia",b"true")],"query_string":b"","scheme":"http","server":("test",80)})
def registry():return {"Home":PageHead(title="Home"),"About":lambda req:PageHead(title="About")}
PageHead=m.PageHead

def test_validate_component():
    with pytest.raises(ValueError):m.validate_component("../page")

def test_validate_head():
    assert m.validate_head(PageHead(title="x")).title=="x"

def test_validate_registry():
    with pytest.raises(TypeError):m.validate_registry({"Home":"x"})

def test_resolve_head():
    assert m.resolve_head(registry(),request(),"About").title=="About"

def test_head_callback():
    assert m.head_callback(registry())(request(),"Home").title=="Home"

def test_head_payload():
    assert m.head_payload(PageHead(title="x"))=={"title":"x","description":""}

def test_preload_inventory():
    assert m.preload_inventory([PageHead(module_preloads=("/a.js",)),PageHead(module_preloads=("/a.js",))])==("/a.js",)

def test_head_changes():
    assert m.head_changes(PageHead(title="a"),PageHead(title="b"))["title_changed"]

def test_registry_coverage():
    assert m.registry_coverage(registry(),["Home","Other"])["missing"]==("Other",)

def test_registered_navigation():
    p=m.registered_navigation(registry()).render(request(),"Home")
    import json
    assert json.loads(p.body)["props"]["pageHead"]["title"]=="Home"
