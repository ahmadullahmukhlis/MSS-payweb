from pyweb.core_router_versioned_group import *
from fastapi import APIRouter
def child_router():
    router=APIRouter()
    @router.get("/users",name="users")
    def users(): return []
    return router
def versioned_router(): return include_version_checked(APIRouter(),child_router(),1)

def test_normalize_api_version():
    assert normalize_api_version(2)=="v2"

def test_version_prefix():
    assert version_prefix(2,"/services/")=="/services/v2"

def test_version_path():
    assert version_path("v1","/users")=="/api/v1/users"

def test_version_route_catalog():
    assert version_route_catalog(versioned_router(),1)[0]["path"]=="/api/v1/users"

def test_version_route_names():
    assert version_route_names(versioned_router(),1)==("users",)

def test_version_inventory():
    assert version_inventory(versioned_router())==("v1",)

def test_version_route_diff():
    router=versioned_router()
    replacement=APIRouter()
    replacement.add_api_route("/accounts",lambda:[],methods=["GET"])
    include_version_checked(router,replacement,2)
    assert version_route_diff(router,1,2)["removed"]==(("/users","GET"),)

def test_require_version_compatible():
    import pytest
    with pytest.raises(ValueError,match="Unknown API version"):
        require_version_compatible(APIRouter(),1,2)
    router=include_version_set(APIRouter(),child_router(),[1,2])
    assert require_version_compatible(router,1,2)=={"added":(),"removed":()}

def test_include_version_checked():
    assert len(include_version_checked(APIRouter(),child_router(),1).routes)==1

def test_include_version_set():
    assert version_inventory(include_version_set(APIRouter(),child_router(),[1,2]))==("v1","v2")
