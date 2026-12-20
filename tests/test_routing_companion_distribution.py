import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/routing/src"))
    return importlib.import_module("mss_pyweb_routing")
def endpoint():return {}
def test_empty(pkg):assert pkg.audit_routes(pkg.Router())["ready"]
def test_one(pkg):
    r=pkg.Router();r.get("/a",endpoint,name="a");assert pkg.audit_routes(r)["routes"]==1
def test_name(pkg):
    r=pkg.Router();r.get("/a",endpoint,name="a");r.get("/b",endpoint,name="a")
    assert pkg.audit_routes(r)["duplicate_names"]==["a"]
def test_conflict(pkg):
    r=pkg.Router();r.get("/a",endpoint,name="a");r.get("/a",endpoint,name="b")
    assert pkg.audit_routes(r)["conflicts"]==[{"method":"GET","path":"/a"}]
def test_methods(pkg):
    r=pkg.Router();r.get("/a",endpoint,name="a");r.post("/a",endpoint,name="b")
    assert pkg.audit_routes(r)["ready"]
def test_multiple(pkg):
    r=pkg.Router();r.match(["GET","POST"],"/a",endpoint,name="a");r.post("/a",endpoint,name="b")
    assert pkg.audit_routes(r)["conflicts"]==[{"method":"POST","path":"/a"}]
def test_budget(pkg):
    r=pkg.Router();r.get("/a",endpoint);r.get("/b",endpoint)
    with pytest.raises(ValueError):pkg.audit_routes(r,maximum=1)
def test_invalid(pkg):
    with pytest.raises(ValueError):pkg.audit_routes(pkg.Router(),maximum=True)
def test_type(pkg):
    with pytest.raises(TypeError):pkg.audit_routes(None)
def test_exports(pkg):assert all(hasattr(pkg,n) for n in pkg.__all__)
