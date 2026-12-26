from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import auth_social_linked_identities_list as identities

def test_bounded_route(monkeypatch):
    calls=[]
    def providers(auth,uid):
        calls.append(uid)
        return ("github","google")
    monkeypatch.setattr(identities,"linked_providers",providers)
    app=FastAPI()
    app.include_router(identities.identities_router(SimpleNamespace(current_user=lambda:{"id":1}),include_count=True))
    response=TestClient(app).get("/auth/social/identities")
    assert response.json()=={"providers":["github","google"],"count":2}
    assert response.headers["vary"]=="Authorization, Cookie"
    assert calls==[1]
