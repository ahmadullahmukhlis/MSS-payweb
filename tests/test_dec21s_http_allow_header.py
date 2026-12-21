import pytest
from fastapi import FastAPI
from starlette.responses import Response
from pyweb import http_allow_header as a
def test_headers(): assert a.allow_from_headers(["GET","POST"])=="GET, POST"
def test_scope(): assert a.allow_from_scope({"headers":[(b"allow",b"GET")]})=="GET"
def test_report(): assert a.allow_report("GET","POST")["allowed"] is False
def test_require():
    with pytest.raises(ValueError): a.allow_require_all("GET",["POST"])
def test_policy(): assert a.allow_policy(["GET"],options=True)=="GET, HEAD, OPTIONS"
def test_apply(): assert a.allow_apply(Response(),["GET"]).headers["allow"]=="GET, HEAD"
def test_response(): assert a.allow_method_response("POST",["GET"]).status_code==405 and a.allow_method_response("GET",["GET"]) is None
def test_dependency():
    from starlette.requests import Request
    assert a.allow_dependency(["GET"])(Request({"type":"http","method":"GET"}))=="GET"
def test_inventory():
    app=FastAPI()
    @app.get("/x")
    def route(): return True
    assert "GET" in a.allow_route_inventory(app.routes)["/x"]
def test_route_report(): assert a.allow_route_report([],"/x","GET")["exists"] is False
