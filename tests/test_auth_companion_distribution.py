import importlib
from pathlib import Path
import pytest
from fastapi import FastAPI,Depends,HTTPException
from fastapi.testclient import TestClient
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/auth/src"))
    return importlib.import_module("mss_pyweb_auth")
def client(pkg,first,second):
    m=pkg.AuthManager().register("api",pkg.CallbackGuard(first)).register("web",pkg.CallbackGuard(second))
    app=FastAPI()
    @app.get("/")
    def route(user=Depends(pkg.require_guards(m,["api","web"]))):return user
    return TestClient(app)
def test_first(pkg):assert client(pkg,lambda r:pkg.Principal(1,{}),lambda r:None).get("/").json()=={"id":1}
def test_fallback(pkg):assert client(pkg,lambda r:None,lambda r:pkg.Principal(2,{})).get("/").json()=={"id":2}
def test_denied(pkg):assert client(pkg,lambda r:None,lambda r:None).get("/").status_code==401
def test_invalid_no_fallback(pkg):
    def bad(r):raise HTTPException(401)
    assert client(pkg,bad,lambda r:pkg.Principal(2,{})).get("/").status_code==401
@pytest.mark.parametrize("names",[[],["api","api"],["missing"],"api",["api",1]])
def test_invalid(pkg,names):
    m=pkg.AuthManager().register("api",pkg.CallbackGuard(lambda r:None))
    with pytest.raises(ValueError):pkg.require_guards(m,names)
def test_exports(pkg):assert all(hasattr(pkg,n) for n in pkg.__all__)
