import base64
from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Request,HTTPException
from fastapi.testclient import TestClient
from pyweb.browser_session_install import browser_session_key,install_browser_sessions_from_env
from pyweb.fortify_install import recent_auth_key_from_env
from pyweb.starter_account_services import AccountServices,install_starter_account_services

KEY=base64.urlsafe_b64encode(b"k"*32).decode()
ENV={"APP_KEY":KEY,"PYWEB_BROWSER_SESSION_INVENTORY":"true"}
def fake_auth():
    def current():return {"id":1}
    def web(request:Request):raise HTTPException(401)
    return SimpleNamespace(db=None,current_user=current,recent_user=current,
        recent_auth=SimpleNamespace(status=lambda *a:{"confirmed":False}),
        guards=SimpleNamespace(require=lambda name:web),sessions=SimpleNamespace(cookie="session"))

def test_signing_key_separation_and_rotation():
    assert browser_session_key(ENV)==browser_session_key(dict(ENV))
    assert browser_session_key(ENV)!=recent_auth_key_from_env(ENV)
    new=base64.urlsafe_b64encode(b"z"*32).decode()
    assert browser_session_key({**ENV,"PYWEB_BROWSER_SESSION_KEY":new})!=browser_session_key(ENV)
    with pytest.raises(ValueError):browser_session_key({})
    with pytest.raises(ValueError):browser_session_key({**ENV,"PYWEB_BROWSER_SESSION_KEY":"bad"})

def test_configuration_and_mount():
    app=FastAPI();auth=fake_auth()
    assert not install_browser_sessions_from_env(app,auth,environ={})
    assert install_browser_sessions_from_env(app,auth,environ=ENV,prefix="/v2")
    before=len(app.routes)
    assert not install_browser_sessions_from_env(app,auth,environ=ENV,prefix="/v2")
    assert len(app.routes)==before
    with TestClient(app) as client:
        assert client.get("/v2/account/session-inventory/counts").status_code==401
        assert client.get("/api/account/session-inventory/counts").status_code==404
    with pytest.raises(ValueError):install_browser_sessions_from_env(app,auth,environ=ENV,prefix="/api")

@pytest.mark.parametrize("env",[{"PYWEB_BROWSER_SESSION_INVENTORY":"yes"},{"PYWEB_BROWSER_SESSION_INVENTORY":"true"},{"PYWEB_BROWSER_SESSION_HANDLE_TTL":"0"},{"PYWEB_BROWSER_SESSION_HANDLE_TTL":"601"}])
def test_invalid_configuration(env):
    app=FastAPI();auth=fake_auth()
    data={**ENV,**env}
    if env=={"PYWEB_BROWSER_SESSION_INVENTORY":"true"}:data.pop("APP_KEY")
    with pytest.raises(ValueError):install_browser_sessions_from_env(app,auth,environ=data)
    assert not getattr(app.state,"mss_browser_session_inventory",False)

def test_requires_recent_auth():
    app=FastAPI();auth=fake_auth();del auth.recent_auth
    with pytest.raises(ValueError):install_browser_sessions_from_env(app,auth,environ=ENV)

def test_generated_services_discover_sessions(monkeypatch):
    monkeypatch.setenv("APP_KEY",KEY)
    monkeypatch.setenv("PYWEB_BROWSER_SESSION_INVENTORY","true")
    app=FastAPI();auth=fake_auth()
    settings=AccountServices.from_env({"PYWEB_BROWSER_SESSION_INVENTORY":"true","PYWEB_ACCOUNT_DISCOVERY":"true"})
    result=install_starter_account_services(app,auth,settings=settings)
    assert result["browser_sessions"]
    with TestClient(app) as client:
        assert client.get("/api/account/capabilities").json()["browser_sessions"]
        app.state.mss_passkeys=object()
        assert client.get("/api/account/capabilities").json()["passkeys"]
