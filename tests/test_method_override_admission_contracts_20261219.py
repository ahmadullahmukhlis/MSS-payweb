import pytest
from pyweb import security_request_method_override_guard as m
from fastapi import FastAPI
from fastapi.testclient import TestClient

def test_override_headers():
    assert m.override_headers([(b"X-HTTP-Method",b"DELETE")])==(b"x-http-method",)

def test_validate_query_keys():
    with pytest.raises(ValueError):m.validate_query_keys(["a&b"])

def test_override_query_keys():
    assert m.override_query_keys(b"%5Fmethod=DELETE")==("_method",)

def test_override_report():
    assert not m.override_report([],b"_method=").get("accepted")

def test_override_status():
    assert m.override_status([],b"q=x") is None

def test_require_no_override():
    from fastapi import HTTPException
    with pytest.raises(HTTPException):m.require_no_override([],b"_method=PUT")

def test_override_rejection():
    assert m.override_rejection().status_code==400

def test_method_override_dependency():
    from fastapi import Depends
    a=FastAPI()
    @a.get("/",dependencies=[Depends(m.method_override_dependency())])
    def endpoint():return {}
    assert TestClient(a).get("/?_method=DELETE").status_code==400

def test_StrictRejectMethodOverride():
    a=FastAPI();a.add_middleware(m.StrictRejectMethodOverride)
    assert TestClient(a).get("/?_method=DELETE").status_code==400

def test_install_override_guard():
    a=FastAPI();assert m.install_override_guard(a) is a
