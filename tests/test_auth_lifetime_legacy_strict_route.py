from types import SimpleNamespace
from contextlib import contextmanager
from fastapi import FastAPI
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient
from pyweb import auth_bearer_token_expiry_endpoint as lifetime

def test_legacy_route(monkeypatch):
    monkeypatch.setattr(lifetime.time,"time",lambda:100)
    class Session:
        def get(self,*args):return SimpleNamespace(user_id=1,expires=110)
    @contextmanager
    def transaction():yield Session()
    auth=SimpleNamespace(bearer=lambda:HTTPAuthorizationCredentials(scheme="Bearer",credentials="token"),current_user=lambda:{"id":1},digest=lambda v:v,db=SimpleNamespace(transaction=transaction))
    app=FastAPI()
    app.include_router(lifetime.lifetime_router(auth))
    response=TestClient(app).get("/auth/token/lifetime")
    assert response.json()=={"expires_at":110,"expires_in":10}
    assert response.headers["vary"]=="Authorization, Cookie"
