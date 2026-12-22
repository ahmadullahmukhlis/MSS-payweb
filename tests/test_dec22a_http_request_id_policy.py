import asyncio,pytest
from pyweb.http_request_id_policy import *
def test_variable():assert correlation_context_variable().get() is None
def test_current():
    with pytest.raises(RuntimeError):correlation_current()
def test_bind():
    with correlation_bind("a"):
        with correlation_bind("b"):assert correlation_current()=="b"
        assert correlation_current()=="a"
    assert correlation_optional() is None
def test_optional():assert correlation_optional() is None
def test_outbound():
    with correlation_bind("a"):assert correlation_outbound({"x-request-id":"bad"})=={"X-Request-ID":"a"}
def test_fields():
    with correlation_bind("a"):assert correlation_fields({"request_id":"bad"})=={"request_id":"a"}
def test_call():
    with correlation_bind("a"):assert correlation_call(lambda h:h["X-Request-ID"])=="a"
def test_async_call():
    async def go(h):return h["X-Request-ID"]
    with correlation_bind("a"):assert asyncio.run(correlation_async_call(go))=="a"
def test_middleware():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    app=FastAPI()
    @app.get("/")
    async def index():return {"id":correlation_current()}
    c=TestClient(correlation_context_middleware(app));r=c.get("/");assert r.json()["id"]==r.headers["X-Request-ID"]
def test_install():
    from fastapi import FastAPI
    app=FastAPI();assert correlation_install_context(app) is app
