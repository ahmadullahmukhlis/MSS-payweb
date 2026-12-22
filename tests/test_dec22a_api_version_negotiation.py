import pytest
from types import SimpleNamespace as N
from starlette.datastructures import Headers
from starlette.responses import Response
from pyweb.api_version_negotiation import *
P=version_header_policy(["v1","v2"],default="v1")
H={"v1":lambda r,u:1,"v2":lambda r,u:2}
def req(version=None):return N(headers=Headers({} if version is None else {"X-API-Version":version}))
def allow(*_):return True
def test_policy():
    with pytest.raises(ValueError):version_header_policy(["v1"],default="v2")
def test_selection():assert version_request_selection(req("v2"),P)=="v2"
def test_registry():
    with pytest.raises(ValueError):version_handler_registry({"v1":H["v1"]},P)
def test_auth():
    with pytest.raises(PermissionError):version_authorized_selection(req(),P,actor=None,authorize=allow)
def test_dispatch():assert version_dispatch(req("v2"),H,P,actor=1,authorize=allow)==("v2",2)
def test_response():assert version_response(Response(),"v2",P).headers["x-api-version"]=="v2"
def test_json():assert version_json_response({"x":1},"v1",P).headers["cache-control"]=="no-store"
def test_endpoint():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    app=FastAPI();app.add_api_route("/",version_dispatch_endpoint(H,P,allow,lambda:1))
    assert TestClient(app).get("/",headers={"X-API-Version":"v2"}).json()==2
def test_install():
    from fastapi import FastAPI
    app=FastAPI();version_dispatch_install(app,"/x",H,P,allow,lambda:1)
    with pytest.raises(ValueError):version_dispatch_install(app,"/x",H,P,allow,lambda:1)
def test_report():assert not version_request_report(req(),P)["explicit"]
