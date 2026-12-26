from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb.starter_account_services import AccountServices,install_starter_account_services

def fake_auth():
    def current(x_user:str=Header("")):
        if not x_user:raise HTTPException(401,"Authentication required")
        return {"id":1}
    def recent():return {"id":1}
    return SimpleNamespace(db=None,current_user=current,recent_user=recent)

def test_environment_flags():
    assert AccountServices.from_env({})==AccountServices()
    assert AccountServices.from_env({"PYWEB_ACCOUNT_ACCESS":"TRUE","PYWEB_ACCOUNT_SECURITY":"true"})==AccountServices(True,True,False)
    for key in ("PYWEB_ACCOUNT_ACCESS","PYWEB_ACCOUNT_SECURITY","PYWEB_ACCOUNT_DISCOVERY"):
        with pytest.raises(ValueError):AccountServices.from_env({key:"yes"})

def test_opt_in_discovery_and_live_registration():
    app=FastAPI();auth=fake_auth()
    assert not install_starter_account_services(app,auth,settings=AccountServices())["access"]
    c=TestClient(app)
    assert c.get("/api/account/capabilities").status_code==404
    settings=AccountServices(True,True,True)
    result=install_starter_account_services(app,auth,settings=settings)
    assert result["access"] and result["security"]
    assert not result["personal_tokens"] and not result["account_deletion"]
    assert c.get("/api/account/capabilities").status_code==401
    h={"X-User":"1"}
    response=c.get("/api/account/capabilities",headers=h)
    assert response.status_code==200
    assert response.headers["cache-control"]=="private, no-store"
    assert response.json()["access"] is True
    assert c.get("/api/account/authorization/roles",headers=h).status_code==404
    app.state.mss_profile_photos_installed=True
    assert c.get("/api/account/capabilities",headers=h).json()["profile_photos"] is True
    before=len(app.routes)
    install_starter_account_services(app,auth,settings=settings)
    assert len(app.routes)==before

def test_configuration_fails_before_partial_installation():
    auth=fake_auth();del auth.recent_user
    app=FastAPI()
    with pytest.raises(ValueError):install_starter_account_services(app,auth,settings=AccountServices(True,True,True))
    assert not getattr(app.state,"mss_authorization_installed",False)
    with pytest.raises(ValueError):install_starter_account_services(app,auth,settings=AccountServices(discovery=True),prefix="/bad/")
