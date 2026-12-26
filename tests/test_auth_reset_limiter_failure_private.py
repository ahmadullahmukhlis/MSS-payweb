from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth_password_reset_confirmation_route import reset_router

def test_limiter_failure_before_body():
    def fail(key):raise RuntimeError("private backend details")
    auth=SimpleNamespace(limiter=SimpleNamespace(allow=fail))
    app=FastAPI()
    app.include_router(reset_router(auth))
    response=TestClient(app).post("/auth/password/reset",content=b"invalid")
    assert response.status_code==503
    assert response.headers["cache-control"]=="no-store"
    assert "private backend details" not in response.text
