from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.sanctum import ScopedTokens
from pyweb.sanctum_routes import token_router

def test_anonymous_token_management_denied():
    service=object.__new__(ScopedTokens)
    calls=[]
    app=FastAPI()
    app.include_router(token_router(SimpleNamespace(current_user=lambda:None),service,lambda *args:calls.append(args) or True))
    response=TestClient(app).get("/account/tokens")
    assert response.status_code==403
    assert response.headers["cache-control"]=="no-store"
    assert not calls
