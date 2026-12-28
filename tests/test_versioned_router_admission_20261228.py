import pytest
from fastapi import APIRouter,Depends
from pyweb import core_router_versioned_group as m

def child(path="/items/{id}"):
    r=APIRouter()
    r.add_api_route(path,lambda:None,methods=["GET"],name="items")
    return r

def test_legacy_registration_rejects_duplicates():
    parent=APIRouter()
    m.include_version(parent,child(),"v1")
    with pytest.raises(ValueError):m.include_version(parent,child("/items/{other}"),"v1")

def test_prefix_and_integer_normalization():
    parent=APIRouter()
    m.include_version(parent,child(),1,prefix="/")
    assert m.version_inventory(parent,prefix="/")==("v1",)
    with pytest.raises(ValueError):m.include_version(parent,child(),2,prefix="/a/../b")

def test_dependencies_preflight():
    parent=APIRouter()
    with pytest.raises(ValueError):m.include_version_set(parent,child(),[1,2],dependencies=[object()])
    assert not parent.routes
    m.include_version_set(parent,child(),[1,2],dependencies=[Depends(lambda:None)])
    assert m.version_inventory(parent)==("v1","v2")

def test_multi_version_collision_is_preflighted():
    parent=APIRouter()
    m.include_version(parent,child(),2)
    with pytest.raises(ValueError):m.include_version_set(parent,child(),[1,2])
    assert m.version_inventory(parent)==("v2",)

def test_contract_and_unknown_version():
    parent=APIRouter()
    m.include_version(parent,child(),1)
    assert m.version_operation_contract(parent,1)=={("/items/{id}","GET"):"items"}
    with pytest.raises(ValueError):m.require_version_compatible(parent,2,1)


@pytest.mark.parametrize("prefix,expected",[("/", "/v1/items/{id}"),("/api/","/api/v1/items/{id}"),("/services/api","/services/api/v1/items/{id}")])
def test_effective_paths_and_dispatch(prefix,expected):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    parent=APIRouter()
    m.include_version(parent,child(),1,prefix=prefix)
    assert m.version_inventory(parent,prefix=prefix)==("v1",)
    assert m.version_route_catalog(parent,1,prefix=prefix)[0]["path"]==expected
    assert m.version_operation_contract(parent,1,prefix=prefix)=={("/items/{id}","GET"):"items"}
    app=FastAPI()
    app.include_router(parent)
    with TestClient(app) as client:
        assert client.get(expected.replace("{id}","123")).status_code==200

def test_nested_includes_and_parent_prefix():
    parent=APIRouter(prefix="/tenant")
    nested=APIRouter(prefix="/nested")
    nested.include_router(child(),prefix="/group")
    m.include_version(parent,nested,1,prefix="/")
    assert m.version_inventory(parent,prefix="/")==("v1",)
    assert m.version_route_catalog(parent,1,prefix="/")[0]["path"]=="/tenant/v1/nested/group/items/{id}"
    with pytest.raises(ValueError,match="Duplicate versioned route"):
        m.include_version(parent,nested,1,prefix="/")

def test_lazy_route_tree_inventory_and_collision():
    # Exercise the newer included-router representation even on older FastAPI.
    from types import SimpleNamespace as N
    leaf=N(routes=[N(path="/items/{id}",methods={"GET"},name="items")])
    group=N(routes=[N(original_router=leaf,include_context=N(prefix="/nested"))])
    parent=N(prefix="",routes=[N(original_router=group,include_context=N(prefix="/v1"))])
    assert m.version_inventory(parent,prefix="/")==("v1",)
    assert m.version_operation_contract(parent,1,prefix="/")=={("/nested/items/{id}","GET"):"items"}
    with pytest.raises(ValueError,match="Duplicate versioned route"):
        m._preflight(parent,group,"/v1")
    leaf.routes.append(N(path="/more",methods={"POST"},name="more"))
    assert m.version_route_names(parent,1,prefix="/")==("items","more")
