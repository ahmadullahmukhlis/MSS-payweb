from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.http_correlation_context import CorrelationMiddleware,request_id

def test_correlation():
    app=FastAPI()
    app.add_middleware(CorrelationMiddleware,trust_incoming=True)
    @app.get("/")
    async def endpoint(): return {"id":request_id.get()}
    response=TestClient(app).get("/",headers={"x-request-id":"example-1"})
    assert response.json()["id"]==response.headers["x-request-id"]=="example-1"
    assert request_id.get() is None
