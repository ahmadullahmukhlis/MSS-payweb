import pytest
import httpx
from pyweb import testing_asgi_request_concurrency as m
import asyncio
from fastapi import FastAPI
def app():
    a=FastAPI()
    @a.get("/ok")
    def ok():return {"ok":True}
    return a

def test_validate_paths():
    with pytest.raises(ValueError):m.validate_paths(["//external"])

def test_validate_concurrency():
    with pytest.raises(ValueError):m.validate_concurrency(True)

def test_status_counts():
    assert m.status_counts([httpx.Response(200),httpx.Response(404)])=={200:1,404:1}

def test_assert_statuses():
    with pytest.raises(AssertionError):m.assert_statuses([httpx.Response(200)],[201])

def test_assert_success():
    with pytest.raises(AssertionError):m.assert_success([httpx.Response(500)])

def test_response_report():
    assert m.response_report([httpx.Response(200,content=b"abc")])["body_bytes"]==3

def test_run_checked():
    assert asyncio.run(m.run_checked(app(),["/ok"]))[0].status_code==200

def test_run_repeated():
    assert len(asyncio.run(m.run_repeated(app(),"/ok",count=3)))==3

def test_run_waves():
    assert len(asyncio.run(m.run_waves(app(),[["/ok"],["/missing"]])))==2

def test_run_report():
    assert asyncio.run(m.run_report(app(),["/ok","/missing"]))["statuses"]=={200:1,404:1}
