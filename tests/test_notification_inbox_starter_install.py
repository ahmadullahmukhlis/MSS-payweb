from types import SimpleNamespace,ModuleType
import sys
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.notification_inbox_install import InboxSettings,install_inbox_from_env
from pyweb.starter_account_services import AccountServices,install_starter_account_services

def test_inbox_requires_explicit_policy(monkeypatch):
    assert InboxSettings.from_env({}) is None
    for env in ({"PYWEB_NOTIFICATION_INBOX":"yes"},{"PYWEB_NOTIFICATION_INBOX":"true"},{"PYWEB_NOTIFICATION_INBOX":"true","PYWEB_NOTIFICATION_INBOX_RECIPIENT":"bad"}):
        with pytest.raises(ValueError):InboxSettings.from_env(env)
    app=FastAPI();auth=SimpleNamespace(db=None,current_user=lambda:{"id":1})
    assert not install_inbox_from_env(app,auth,environ={})
    assert TestClient(app).get("/api/account/notifications").status_code==404
    module=ModuleType("inbox_test_callbacks")
    module.recipient=lambda user:str(user["id"])
    module.policy=lambda user,recipient,action:False
    monkeypatch.setitem(sys.modules,module.__name__,module)
    env={"PYWEB_NOTIFICATION_INBOX":"true","PYWEB_NOTIFICATION_INBOX_RECIPIENT":"inbox_test_callbacks:recipient","PYWEB_NOTIFICATION_INBOX_POLICY":"inbox_test_callbacks:policy"}
    for key,value in env.items():monkeypatch.setenv(key,value)
    settings=AccountServices.from_env({**env,"PYWEB_ACCOUNT_DISCOVERY":"true"})
    assert settings.notification_inbox
    assert install_starter_account_services(app,auth,settings=settings)["notification_inbox"]
    assert TestClient(app).get("/api/account/notifications").status_code==403
    assert TestClient(app).get("/api/account/capabilities").json()["notification_inbox"]
    n=len(app.routes);install_starter_account_services(app,auth,settings=settings)
    assert len(app.routes)==n
    async def asynchronous(*args):return True
    module.policy=asynchronous
    with pytest.raises(ValueError):install_inbox_from_env(FastAPI(),auth,environ=env)
