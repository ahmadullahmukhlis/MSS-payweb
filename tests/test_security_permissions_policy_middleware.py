from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.security_permissions_policy_middleware import PermissionsPolicy
def test_policy():
    app=FastAPI()
    app.add_middleware(PermissionsPolicy,disabled=["camera","microphone"])
    assert TestClient(app).get("/missing").headers["permissions-policy"]=="camera=(), microphone=()"
