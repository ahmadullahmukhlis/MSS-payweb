import pytest
from fastapi import FastAPI,Depends,Response
from fastapi.testclient import TestClient
from pyweb import api_version_negotiation as v
S=("v10","v1","v2")
def test_number(): assert v.version_number("v10")==10
def test_sorted(): assert v.sorted_versions(S)==("v1","v2","v10")
def test_oldest(): assert v.oldest_version(S)=="v1"
def test_next(): assert v.next_version("v2",S)=="v10" and v.next_version("v10",S) is None
def test_previous(): assert v.previous_version("v2",S)=="v1"
def test_changes(): assert v.version_changes(["v1","v2"],["v2","v3"])=={"added":("v3",),"removed":("v1",)}
def test_headers():
    assert v.version_from_headers([],S,default="v1")=="v1"
    with pytest.raises(ValueError): v.version_from_headers(["v1","v2"],S,default="v1")
def test_report(): assert v.version_report("v1",S,default="v2",deprecated=["v1"])["deprecated"]
def test_dependency():
    app=FastAPI()
    @app.get("/")
    def route(version=Depends(v.version_dependency(S,default="v1"))): return {"version":version}
    c=TestClient(app)
    assert c.get("/",headers={"X-API-Version":"v2"}).json()=={"version":"v2"}
    assert c.get("/",headers={"X-API-Version":"v3"}).status_code==400
def test_response(): assert v.apply_version_header(Response(),"v2",S,default="v1").headers["vary"]=="X-API-Version"
