import pytest
from pyweb import deployment_health_probes as m
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import JSONResponse
def response(status=200,body=None):
    return JSONResponse({"status":"ok"} if body is None else body,status_code=status,headers={"Cache-Control":"no-store"})

def test_validate_health_path():
    with pytest.raises(ValueError):m.validate_health_path("/debug")

def test_validate_health_body():
    with pytest.raises(ValueError):m.validate_health_body({"status":"ok","secret":"x"})

def test_expected_health_status():
    assert m.expected_health_status({"status":"unavailable"})==503

def test_validate_health_headers():
    assert m.validate_health_headers(response().headers)

def test_inspect_health_response():
    import httpx
    r=httpx.Response(503,json={"status":"unavailable"},headers={"cache-control":"no-store"})
    assert m.inspect_health_response(r)["status"]=="unavailable"

def test_check_endpoint():
    a=FastAPI()
    a.get("/health/live")(lambda:response())
    assert m.check_endpoint(TestClient(a),"/health/live")["status"]=="ok"

def test_health_pair():
    a=FastAPI()
    a.get("/health/live")(lambda:response())
    a.get("/health/ready")(lambda:response(503,{"status":"unavailable"}))
    assert m.health_pair(TestClient(a))=={"live":True,"ready":False}

def test_require_healthy():
    from unittest.mock import patch
    with patch.object(m,"health_pair",return_value={"live":True,"ready":False}):
        with pytest.raises(RuntimeError):m.require_healthy(None)

def test_failed_checks():
    assert m.failed_checks({"status":"unavailable","checks":{"database":"unavailable"}})==("database",)

def test_health_regression():
    assert m.health_regression({"status":"ok","checks":{"db":"ok"}},{"status":"unavailable","checks":{"db":"unavailable"}})["new_failures"]==("db",)
