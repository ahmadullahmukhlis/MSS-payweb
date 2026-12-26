from types import SimpleNamespace
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
import pyweb.personal_token_install as install

def user():return {"id":1}
def policy(*args):return True
def other(*args):return True
def auth():return SimpleNamespace(db=object(),current_user=user,recent_user=user)

def test_configuration_is_immutable():
    app=FastAPI();a=auth()
    config=dict(abilities=["read","write"],authorize=policy,guards={"both":["read","write"]})
    first=install.install_personal_tokens(app,a,**config)
    assert install.install_personal_tokens(app,a,**{**config,"abilities":["write","read"]}) is first
    for changed in ({"abilities":["read","write","export"]},{"authorize":other},{"prefix":"/v2"},{"lifecycle":True},{"guards":{"both":{"mode":"any","abilities":["read","write"]}}},{"guards":{"other":["read"]}}):
        with pytest.raises(ValueError):install.install_personal_tokens(app,a,**{**config,**changed})
    assert app.state.mss_personal_access.names()==("both",)

def test_environment_guards_and_prefix(monkeypatch):
    monkeypatch.setattr(install,"import_module",lambda _:SimpleNamespace(policy=policy))
    env={"PYWEB_PERSONAL_TOKENS":"true","PYWEB_PERSONAL_TOKEN_ABILITIES":"read,write","PYWEB_PERSONAL_TOKEN_POLICY":"app.policies:policy","PYWEB_PERSONAL_TOKEN_GUARDS":'{"either":{"mode":"any","abilities":["read","write"]}}',"PYWEB_PERSONAL_TOKEN_PREFIX":"/v2"}
    app=FastAPI();a=auth()
    service=install.install_personal_tokens_from_env(app,a,environ=env)
    assert install.install_personal_tokens_from_env(app,a,environ=env) is service
    assert app.state.mss_personal_access.names()==("either",)
    assert TestClient(app).get("/v2/account/personal-access/status").json()["abilities"]==["read","write"]
    assert TestClient(app).get("/api/account/personal-access/status").status_code==404
    for key,value in (("PYWEB_PERSONAL_TOKENS","false"),("PYWEB_PERSONAL_TOKEN_ABILITIES","read,write,export"),("PYWEB_PERSONAL_TOKEN_GUARDS","{}"),("PYWEB_PERSONAL_TOKEN_PREFIX","/api")):
        with pytest.raises(ValueError):install.install_personal_tokens_from_env(app,a,environ={**env,key:value})

@pytest.mark.parametrize("raw",['{"x":["read"],"x":["read"]}','{"x":["read","read"]}','{"x":["unknown"]}','null','[]','{"x":{"mode":"bad","abilities":["read"]}}'])
def test_invalid_guard_json_is_rejected(raw,monkeypatch):
    monkeypatch.setattr(install,"import_module",lambda _:SimpleNamespace(policy=policy))
    env={"PYWEB_PERSONAL_TOKENS":"true","PYWEB_PERSONAL_TOKEN_ABILITIES":"read","PYWEB_PERSONAL_TOKEN_POLICY":"app.policies:policy","PYWEB_PERSONAL_TOKEN_GUARDS":raw}
    app=FastAPI()
    with pytest.raises(ValueError):install.install_personal_tokens_from_env(app,auth(),environ=env)
    assert not getattr(app.state,"mss_personal_access",None)
