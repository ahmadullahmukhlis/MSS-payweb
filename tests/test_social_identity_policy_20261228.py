import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from types import SimpleNamespace as N
from pyweb import auth_social_linked_identities_list as m

def test_bad_principal_is_private():
    auth=N(current_user=lambda:{"id":True})
    app=FastAPI();app.include_router(m.identities_router(auth))
    r=TestClient(app).get("/auth/social/identities")
    assert r.status_code==403 and r.headers["cache-control"]=="no-store"

def test_storage_failure_is_private():
    def fail():raise RuntimeError("private error")
    auth=N(current_user=lambda:{"id":1},db=N(transaction=fail))
    app=FastAPI();app.include_router(m.provider_readiness_router(auth,["google"]))
    r=TestClient(app).get("/auth/social/identity-readiness")
    assert r.status_code==503 and "private error" not in r.text and r.headers["cache-control"]=="no-store"

def test_invalid_provider_inventory():
    for values in (None,{"google":1},[[]]):
        with pytest.raises(ValueError):m.normalize_providers(values)

def test_policy_configuration_and_snapshot(monkeypatch):
    auth=N(current_user=lambda:{"id":1})
    with pytest.raises(ValueError):m.provider_policy_router(auth,required=["google"],allowed=["github"])
    monkeypatch.setattr(m,"linked_providers",lambda *_:("github",))
    required=["google"];app=FastAPI();app.include_router(m.provider_policy_router(auth,required=required,allowed=["github","google"]))
    required.clear()
    r=TestClient(app).get("/auth/social/identity-policy")
    assert r.json()["missing"]==["google"] and r.json()["satisfied"] is False
    assert r.headers["cache-control"]=="no-store"

def test_authorization_before_storage():
    with pytest.raises(PermissionError):m.authorized_providers(None,1,actor=1,authorize=lambda *_:1)
