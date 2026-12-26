import pytest
from types import SimpleNamespace
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.database_notifications import NotificationContent,DatabaseNotifications
from pyweb.notification_read_state import InboxReadRow
from pyweb.notification_content_install import ContentSettings,install_notification_content,install_content_from_env
from pyweb.starter_account_services import AccountServices,installed_capabilities

def test_content_installation(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"inbox.db"))
    try:
        InboxReadRow.__table__.create(db.engine);NotificationContent.__table__.create(db.engine)
        DatabaseNotifications(db).send("1","a","orders",{"title":"Private"})
        def current(x_user:int=Header(1)):return {"id":x_user}
        auth=SimpleNamespace(db=db,current_user=current)
        app=FastAPI();c=TestClient(app)
        assert not install_content_from_env(app,auth,environ={})
        assert not installed_capabilities(app)["notification_content"]
        recipient=lambda u:str(u["id"]);policy=lambda u,r,a:u["id"]!=3
        assert install_notification_content(app,auth,recipient_for=recipient,authorize=policy)
        assert not install_notification_content(app,auth,recipient_for=recipient,authorize=policy)
        assert installed_capabilities(app)["notification_content"]
        assert c.get("/api/account/notification-content/detail?notification_id=a").json()["payload"]=={"title":"Private"}
        assert c.get("/api/account/notification-content/detail?notification_id=a",headers={"X-User":"2"}).status_code==404
        assert c.get("/api/account/notification-content",headers={"X-User":"3"}).status_code==403
        with pytest.raises(ValueError):install_notification_content(app,auth,recipient_for=recipient,authorize=policy,prefix="/other")
        with pytest.raises(ValueError):ContentSettings.from_env({"PYWEB_NOTIFICATION_CONTENT":"true"})
        assert AccountServices.from_env({"PYWEB_NOTIFICATION_CONTENT":"true"}).notification_content
    finally:db.dispose()
