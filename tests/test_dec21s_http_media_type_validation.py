import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import http_media_type_validation as m
def test_headers():
    assert m.content_type_from_headers(["application/json"])=="application/json"
    with pytest.raises(ValueError): m.content_type_from_headers(["text/plain","application/json"])
def test_scope(): assert m.content_type_from_scope({"headers":[(b"content-type",b"text/plain")]})=="text/plain"
def test_json(): assert m.require_json_media("application/problem+json")=="application/problem+json"
def test_header(): assert m.media_parameters(m.media_header("text/plain",{"charset":"utf-8"}))=={"charset":"utf-8"}
def test_charset(): assert m.media_with_charset("text/plain")=='text/plain; charset="utf-8"'
def test_matches(): assert m.media_matches("TEXT/PLAIN","text/plain; charset=utf-8")
def test_inventory(): assert m.media_inventory(["text/plain","TEXT/PLAIN"])==("text/plain",)
def test_allowed(): assert m.media_allowed("text/plain",["text/plain"]) and not m.media_allowed("bad",["text/plain"])
def test_decode():
    assert m.decode_json_media("application/json",b'{"a":1}')=={"a":1}
    with pytest.raises(ValueError): m.decode_json_media("text/plain",b'{}')
def test_dependency():
    app=FastAPI()
    @app.post("/")
    def route(kind=Depends(m.media_dependency(["application/json"]))): return kind
    c=TestClient(app)
    assert c.post("/",json={}).status_code==200
    assert c.post("/",content="x",headers={"Content-Type":"text/plain"}).status_code==415
