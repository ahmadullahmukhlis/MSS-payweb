import pytest
from pyweb import deployment_trusted_cors_origin_contract as m
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient
import httpx
def client():
    a=FastAPI()
    a.add_middleware(CORSMiddleware,allow_origins=["https://app.example"],allow_methods=["GET"],allow_headers=["x-test"],allow_credentials=True)
    @a.get("/items")
    def items():return []
    return TestClient(a)
def policy():return ("https://app.example",)

def test_validate_test_origin():
    with pytest.raises(ValueError):m.validate_test_origin("*")

def test_validate_preflight_method():
    with pytest.raises(ValueError):m.validate_preflight_method("TRACE")

def test_validate_test_headers():
    assert m.validate_test_headers(["x-test"])==("x-test",)

def test_preflight_headers():
    assert m.preflight_headers("https://app.example","GET",["x-test"])["Access-Control-Request-Headers"]=="x-test"

def test_cors_observation():
    r=httpx.Response(200,headers={"Access-Control-Allow-Origin":"*"});assert m.cors_observation(r,"https://app.example")["wildcard"]

def test_check_preflight():
    assert m.check_preflight(client(),"/items","https://app.example","GET",headers=["x-test"])["origin_allowed"]

def test_require_allowed_preflight():
    assert m.require_allowed_preflight(m.check_preflight(client(),"/items","https://app.example","GET"),credentials=True)["origin_allowed"]

def test_require_denied_preflight():
    assert not m.require_denied_preflight(m.check_preflight(client(),"/items","https://other.example","GET"))["origin_allowed"]

def test_origin_regression_report():
    assert m.origin_regression_report(client(),"/items",allowed=policy(),denied=["https://other.example"],credentials=True)["ready"]

def test_require_origin_regression():
    with pytest.raises(AssertionError):m.require_origin_regression(client(),"/items",allowed=["https://other.example"],denied=policy())
