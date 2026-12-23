import pytest
from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.http_form_redirect import *
def test_path():
    assert form_redirect_path("/orders/1")=="/orders/1"
    for path in ("//evil.example","/a/../b","/%2f%2fevil","https://evil.example"):
        with pytest.raises(ValueError):form_redirect_path(path)
def test_query():
    assert form_redirect_query([("tag","a"),("tag","b")])==(("tag","a"),("tag","b"))
def test_location():
    assert form_redirect_location("/orders",[("q","a b")])=="/orders?q=a+b"
def test_method():
    with pytest.raises(ValueError):form_redirect_method("GET")
def test_headers():
    assert form_redirect_headers()["Cache-Control"]=="no-store"
def test_response():
    r=form_redirect_response("/orders")
    assert r.status_code==303 and r.headers["location"]=="/orders"
def test_named():
    app=FastAPI()
    @app.get("/orders/{id}",name="orders.show")
    def show(id:int):return {"id":id}
    @app.post("/submit")
    def submit(request:Request):return form_redirect_named(request,"orders.show",id=3)
    assert TestClient(app).post("/submit",follow_redirects=False).headers["location"]=="/orders/3"
def test_allowed():
    with pytest.raises(PermissionError):form_redirect_allowed("/admin",["/orders"])
def test_selected():
    assert form_redirect_selected("/orders",["/orders"]).status_code==303
def test_flash():
    from types import SimpleNamespace
    values=[]
    flash=SimpleNamespace(put_many=lambda req,data:values.append(data))
    req=SimpleNamespace(method="POST")
    with pytest.raises(ValueError):form_redirect_with_flash(req,flash,"//evil",{"ok":True})
    assert not values
    assert form_redirect_with_flash(req,flash,"/orders",{"ok":True}).status_code==303
    assert values==[{"ok":True}]
