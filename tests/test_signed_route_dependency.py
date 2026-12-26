import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.signed_urls import SignedURLs
from pyweb.signed_route_link_registry import SignedRoute,SignedRouteRegistry

def test_signed_registry_enforces_route_and_policy():
    signer=SignedURLs(b"k"*32,scope="test")
    source={"report":SignedRoute("/report",("id",),("format",),60)}
    registry=SignedRouteRegistry(signer,source)
    source.clear()
    with pytest.raises(TypeError):registry.routes["bad"]=SignedRoute("/bad")
    assert registry.catalog()["report"]["ttl"]==60
    app=FastAPI()
    @app.get("/report")
    def report(params=Depends(registry.dependency("report",authorize=lambda request,params:params["id"]=="1"))):
        return params
    c=TestClient(app)
    url=registry.issue("report",{"id":"1"})
    assert c.get(url).json()=={"id":"1"}
    assert c.get(registry.issue("report",{"id":"2"})).status_code==403
    assert c.get(signer.temporary("/report",{"extra":"x","id":"1"})).status_code==403
    assert c.get(url.replace("/report","/%72eport")).status_code==403
    assert c.get(url.replace("id=1","id=2")).status_code==403
    assert registry.verify_many([("report",url)])==({"id":"1"},)
    assert len(registry.issue_many([("report",{"id":"1"})]))==1
    with pytest.raises(ValueError):registry.verify("report",url+"#fragment")
    with pytest.raises(ValueError):registry.issue_many([])
