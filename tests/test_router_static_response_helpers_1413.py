from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.core import Router

def test_routes_for_name():
    r=Router();r.get("/a",lambda:1,name="a")
    assert r.routes_for_name("a")[0]["path"]=="/a"

def test_prefix():
    r=Router();r.get("/api/items",lambda:1);r.get("/api2",lambda:2)
    assert [row["path"] for row in r.routes_under("/api")]==["/api/items"]

def test_duplicate_names():
    r=Router();r.get("/a",lambda:1,name="x");r.get("/b",lambda:2,name="x")
    assert r.duplicate_route_names()==("x",)

def test_text():
    r=Router();r.text_response("/health","ok")
    app=FastAPI();app.include_router(r)
    response=TestClient(app).get("/health")
    assert response.text=="ok"
    assert response.headers["content-type"].startswith("text/plain")

def test_json_snapshot():
    value={"ok":True}
    r=Router();r.json_response("/health",value)
    value["ok"]=False
    app=FastAPI();app.include_router(r)
    assert TestClient(app).get("/health").json()=={"ok":True}
