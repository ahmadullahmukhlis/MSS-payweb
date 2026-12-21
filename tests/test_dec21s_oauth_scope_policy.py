import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.oauth_scope_policy import ScopePolicy
def p(): return ScopePolicy(["read","write"],defaults=["read"])
def test_defaults(): assert p().with_defaults(["write"]).request()==frozenset(["write"])
def test_intersect(): assert p().intersect(ScopePolicy(["read","admin"])).allowed_scopes()==("read",)
def test_revoke(): assert p().revoke("read write","write")=="read"
def test_delegate():
    assert p().delegate("read write","read")=="read"
    with pytest.raises(PermissionError): p().delegate("read","write")
def test_any(): assert p().permits_any("read",["read","write"]) and not p().permits_any("read admin",["read"])
def test_require_any():
    with pytest.raises(PermissionError): p().require_any("read",["write"])
def test_report(): assert p().grant_report("read","write")["missing"]==("write",)
def test_dependency():
    app=FastAPI()
    @app.get("/")
    def route(scopes=Depends(p().scope_dependency(lambda r:r.headers.get("X-Test-Scopes"),["write"]))): return {"ok":True}
    c=TestClient(app)
    assert c.get("/").status_code==401
    assert c.get("/",headers={"X-Test-Scopes":"read"}).status_code==403
    assert c.get("/",headers={"X-Test-Scopes":"write"}).status_code==200
def test_guard():
    guard=p().grant_guard(["read"],lambda x:x+1)
    assert guard("read",1)==2
    with pytest.raises(PermissionError): guard("write",1)
def test_catalog(): assert p().scope_catalog()==({"scope":"read","default":True},{"scope":"write","default":False})
