import asyncio
import httpx
import pytest
from pyweb import testing_asgi_request_concurrency as m
from fastapi import FastAPI
def app():
    a=FastAPI()
    @a.get("/ok")
    def ok():return {"ok":True}
    return a

def test_validate_concurrency():
    with pytest.raises(ValueError):m.validate_concurrency(True)

def test_validate_path():
    with pytest.raises(ValueError):m.validate_path("//example.com")

def test_prepare_requests():
    assert m.prepare_requests([("GET","/ok")])==(("GET","/ok"),)

def test_execute_scenarios():
    assert asyncio.run(m.execute_scenarios(app(),[("GET","/ok")]))[0].status_code==200

def test_status_counts():
    assert m.status_counts([httpx.Response(200),httpx.Response(404)])=={200:1,404:1}

def test_require_statuses():
    with pytest.raises(AssertionError):m.require_statuses([httpx.Response(400)],[200])

def test_response_jsons():
    assert m.response_jsons([httpx.Response(200,json={"ok":True})])==({"ok":True},)

def test_require_header():
    assert m.require_header([httpx.Response(200,headers={"x-test":"yes"})],"x-test","yes")

def test_request_report():
    assert asyncio.run(m.request_report(app(),[("GET","/ok"),("GET","/missing")]))["statuses"]=={200:1,404:1}

def test_assert_concurrent_success():
    with pytest.raises(AssertionError):asyncio.run(m.assert_concurrent_success(app(),[("GET","/missing")]))
