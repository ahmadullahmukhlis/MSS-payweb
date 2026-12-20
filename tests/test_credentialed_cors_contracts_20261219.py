import pytest
from pyweb import security_cors_credential_contract as m
from fastapi import FastAPI
from fastapi.testclient import TestClient

def test_canonical_origin():
    assert m.canonical_origin("https://EXAMPLE.com:443")=="https://example.com"

def test_normalize_origins():
    assert m.normalize_origins(["https://a.com","https://A.com"])==("https://a.com",)

def test_origin_allowed():
    assert not m.origin_allowed("null",["https://a.com"])

def test_require_origin():
    with pytest.raises(PermissionError):m.require_origin("https://b.com",["https://a.com"])

def test_validate_methods():
    with pytest.raises(ValueError):m.validate_methods(["*"])

def test_validate_headers():
    assert m.validate_headers(["X-Test","x-test"])==("x-test",)

def test_cors_options():
    assert m.cors_options(["https://a.com"])["allow_credentials"]

def test_install_credentialed_cors():
    a=FastAPI();m.install_credentialed_cors(a,["https://a.com"]);r=TestClient(a).get("/missing",headers={"Origin":"https://a.com"});assert r.headers["access-control-allow-origin"]=="https://a.com"

def test_origin_changes():
    assert m.origin_changes(["https://a.com"],["https://b.com"])["added"]==("https://b.com",)

def test_cors_report():
    assert m.cors_report(["https://a.com"])["origins"]==1
