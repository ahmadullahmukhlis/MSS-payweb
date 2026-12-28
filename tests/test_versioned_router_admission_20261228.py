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
