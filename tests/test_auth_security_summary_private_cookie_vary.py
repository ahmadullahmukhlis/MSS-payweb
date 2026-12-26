from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import auth_account_security_summary as summary

def test_summary_uses_bounded_loader(monkeypatch):
    monkeypatch.setattr(summary,"load_security_summary",lambda auth,uid:{"email_verified":True,"mfa_enabled":False,"social_providers":["github"]})
    app=FastAPI()
    app.include_router(summary.security_summary_router(SimpleNamespace(current_user=lambda:{"id":1}),include_provider_count=True))
    response=TestClient(app).get("/auth/security/summary")
    assert response.json()["social_provider_count"]==1
    assert response.headers["vary"]=="Authorization, Cookie"
    assert response.headers["cache-control"]=="no-store"
