import pytest
from fastapi import FastAPI
from pyweb.auth_route_guard_registry import *
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal
manager=AuthManager()
manager.register("api",CallbackGuard(lambda request:Principal(1,{})))
p=GuardProfiles(manager,{"user":["api"]});R={"POST /x":{"profile":"user","mode":"required"}}
def app():
    a=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    a.add_api_route("/x",lambda:None,methods=["POST"]);return a
def test_key():assert guard_route_key("post","/x")=="POST /x"
def test_catalog():assert "POST /x" in guard_route_catalog(app())
def test_policy():assert guard_route_policy(p,R)==R
def test_coverage():assert guard_route_coverage(app(),p,{})["missing"]==("POST /x",)
def test_required():
    with pytest.raises(RuntimeError):guard_route_require_coverage(app(),p,{})
def test_mutations():assert guard_route_required_mutations(p,{"POST /x":{"profile":"user","mode":"guest"}})==("POST /x",)
def test_changes():assert guard_route_policy_changes(p,R,{})["removed"]==("POST /x",)
def test_digest():assert len(guard_route_policy_digest(p,R))==64
def test_confirm():assert guard_route_policy_confirm(p,R,guard_route_policy_digest(p,R))==R
def test_dependency():
    dependency=guard_route_dependency(p,R,"POST","/x")
    assert dependency.__pyweb_guard_contract__==(manager,"required",("api",))
    assert dependency(None)=={"id":1}

def test_included_guard_is_audited():
    from fastapi import APIRouter,Depends
    child=APIRouter()
    child.add_api_route("/x",lambda:None,methods=["POST"])
    parent=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    parent.include_router(child,prefix="/v1",dependencies=[Depends(p.dependency("user"))])
    policy={"POST /v1/x":{"profile":"user","mode":"required"}}
    assert guard_route_coverage(parent,p,policy)["missing"]==()
    assert guard_route_require_installed(parent,p,policy)["installed"]==("POST /v1/x",)

