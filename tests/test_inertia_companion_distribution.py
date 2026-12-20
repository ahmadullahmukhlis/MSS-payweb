import importlib
from pathlib import Path
import pytest
from fastapi import FastAPI,HTTPException
from fastapi.testclient import TestClient
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/inertia/src"))
    return importlib.import_module("mss_pyweb_inertia")
def router(pkg):return pkg.PageRouter(pkg.Inertia())
def client(r):
    app=FastAPI();app.include_router(r.router);return TestClient(app)
def test_exports(pkg):assert all(hasattr(pkg,n) for n in pkg.__all__)
def test_json(pkg):
    r=router(pkg).page("/x","X",name="x",props=lambda req:{"hello":"world"})
    assert client(r).get("/x",headers={"X-Inertia":"true"}).json()["props"]=={"hello":"world"}
def test_html(pkg):assert 'data-page' in client(router(pkg).page("/","Home",name="home")).get("/").text
def test_request(pkg):
    r=router(pkg).page("/x","X",name="x",props=lambda req:{"q":req.query_params.get("q")})
    assert client(r).get("/x?q=a",headers={"X-Inertia":"true"}).json()["props"]["q"]=="a"
def test_deny(pkg):
    def deny():raise HTTPException(403)
    r=router(pkg).page("/x","X",name="x",authorize=deny)
    assert client(r).get("/x").status_code==403
def test_duplicate_path(pkg):
    r=router(pkg).page("/x","X",name="x")
    with pytest.raises(ValueError):r.page("/x","Y",name="y")
def test_duplicate_name(pkg):
    r=router(pkg).page("/x","X",name="x")
    with pytest.raises(ValueError):r.page("/y","Y",name="x")
def test_external(pkg):
    with pytest.raises(ValueError):router(pkg).page("//example.org","X",name="x")
def test_bad_component(pkg):
    with pytest.raises(ValueError):router(pkg).page("/x","../X",name="x")
def test_bad_props(pkg):
    with pytest.raises(TypeError):router(pkg).page("/x","X",name="x",props={})
