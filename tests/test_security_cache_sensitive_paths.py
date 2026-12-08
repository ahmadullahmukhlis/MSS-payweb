from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.security_cache_sensitive_paths import SensitiveCachePolicy
def test_policy():
    app=FastAPI()
    app.add_middleware(SensitiveCachePolicy,paths=["/auth"])
    c=TestClient(app)
    assert c.get("/auth/missing").headers["cache-control"]=="private, no-store"
    assert "cache-control" not in c.get("/author").headers
