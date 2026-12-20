import pytest
from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.http_request_id_policy import request_id,RequestIdMiddleware
def test_request_id():
    assert len(request_id())==32
    assert request_id()!=request_id()
    assert request_id("a-1")=="a-1"
    with pytest.raises(ValueError): request_id("a\n")
    app=FastAPI()
    app.add_middleware(RequestIdMiddleware)
    @app.get("/")
    def endpoint(request:Request): return {"id":request.state.request_id}
    r=TestClient(app).get("/")
    assert r.json()["id"]==r.headers["x-request-id"]
