import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import http_prefer_return as p
def test_scope(): assert p.preference_from_scope({"headers":[(b"prefer",b"return=minimal")]})=="minimal"
def test_dependency():
    app=FastAPI()
    @app.get("/")
    def route(preference=Depends(p.preference_dependency())): return preference
    c=TestClient(app)
    assert c.get("/",headers={"Prefer":"return=minimal"}).json()=="minimal"
    assert c.get("/",headers={"Prefer":"return=invalid"}).status_code==400
def test_supported(): assert not p.preference_supported("return=minimal",["representation"])
def test_require():
    with pytest.raises(ValueError): p.preference_require("return=minimal",["representation"])
def test_callback(): assert p.preference_callback("return=minimal",lambda:pytest.fail("called")).status_code==204
def test_create(): assert p.preference_create("return=minimal",lambda:pytest.fail("called"),location="/items/1").headers["location"]=="/items/1"
def test_update(): assert p.preference_update("return=representation",lambda:{"id":1}).status_code==200
def test_delete(): assert p.preference_delete("return=minimal",lambda:pytest.fail("called")).status_code==204
def test_applied(): assert p.preference_applied_value(p.minimal_response())=="minimal"
def test_report(): assert p.preference_response_report(p.minimal_response())=={"status":204,"applied":"minimal","varies":True}
