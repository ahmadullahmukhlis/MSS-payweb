from types import SimpleNamespace
import importlib
import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.personal_token_install import install_personal_tokens,install_personal_tokens_from_env
from pyweb.core_router_versioned_group import _http_route_inventory

def resolver():return {"id":1}
def policy(*args):return True
def auth():return SimpleNamespace(db=object(),current_user=resolver,recent_user=resolver)

def test_lifecycle_optional_and_named_guards():
    app=FastAPI();a=auth()
    service=install_personal_tokens(app,a,abilities=["read","write"],authorize=policy,lifecycle=True,guards={"either":{"mode":"any","abilities":["read","write"]}})
    registry=app.state.mss_personal_access
    assert registry.service is service and registry.names()==("either",)
    assert callable(registry.require("either"))
    assert TestClient(app).get("/api/account/personal-access/status").json()["lifecycle"] is True
    routes=tuple(_http_route_inventory(app))
    assert sum(r["path"]=="/api/account/personal-token-lifecycle/counts" and "GET" in r["methods"] for r in routes)==1

def test_environment_lifecycle(monkeypatch):
    mod=importlib.import_module("pyweb.personal_token_install")
    monkeypatch.setattr(mod,"import_module",lambda name:SimpleNamespace(authorize=policy))
    monkeypatch.setenv("PYWEB_PERSONAL_TOKENS","true")
    monkeypatch.setenv("PYWEB_PERSONAL_TOKEN_ABILITIES","read")
    monkeypatch.setenv("PYWEB_PERSONAL_TOKEN_POLICY","app.policies:authorize")
    monkeypatch.setenv("PYWEB_PERSONAL_TOKEN_LIFECYCLE","true")
    app=FastAPI();a=auth()
    service=install_personal_tokens_from_env(app,a)
    assert install_personal_tokens_from_env(app,a) is service
    with pytest.raises(RuntimeError):install_personal_tokens_from_env(app,auth())
    monkeypatch.setenv("PYWEB_PERSONAL_TOKEN_LIFECYCLE","false")
    with pytest.raises(ValueError):install_personal_tokens_from_env(app,a)
    monkeypatch.setenv("PYWEB_PERSONAL_TOKEN_LIFECYCLE","invalid")
    with pytest.raises(ValueError):install_personal_tokens_from_env(FastAPI(),a)

def test_default_and_strict_configuration():
    app=FastAPI();a=auth()
    with pytest.raises(ValueError):install_personal_tokens(app,a,abilities=["read"],authorize=policy,lifecycle=1)
    assert not getattr(app.state,"mss_personal_access",None)
    install_personal_tokens(app,a,abilities=["read"],authorize=policy)
    assert TestClient(app).get("/api/account/personal-access/status").json()["lifecycle"] is False
    assert not any(r["path"].startswith("/api/account/personal-token-lifecycle/") for r in _http_route_inventory(app))
