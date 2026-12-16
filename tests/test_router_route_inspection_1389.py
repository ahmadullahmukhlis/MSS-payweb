from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.core import Router
import pytest

@pytest.fixture
def router():
    r=Router()
    r.get("/items",lambda:[],name="items.index")
    r.post("/items",lambda:{"ok":True},name="items.store")
    return r

def test_catalog(router):
    assert router.route_catalog()[0]=={"name":"items.index","path":"/items","methods":("GET",)}

def test_named_route(router):
    assert router.has_named_route("items.store")
    assert not router.has_named_route("missing")

def test_route_methods(router):assert router.route_methods("/items")==("GET","POST")

def test_method_filter(router):assert [row["name"] for row in router.routes_for_method("post")]==["items.store"]

def test_no_content(router):
    router.no_content("/health",name="health")
    app=FastAPI();app.include_router(router)
    response=TestClient(app).get("/health")
    assert response.status_code==204 and response.content==b""
