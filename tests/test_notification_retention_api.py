from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
import pytest
from pyweb.database import Database
from pyweb.database_notifications import DatabaseNotifications,NotificationContent
from pyweb.notification_read_state import InboxReadRow
from pyweb.notification_retention_api import install_notification_retention

def test_reviewed_retention_api(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"retention.db"))
    try:
        InboxReadRow.__table__.create(db.engine);NotificationContent.__table__.create(db.engine)
        service=DatabaseNotifications(db);now=datetime(2026,1,20,tzinfo=timezone.utc);old=now-timedelta(days=10)
        service.send_many([("1","a","orders",{}),("1","b","orders",{}),("2","a","orders",{})],created=old)
        service.read_state.mark_read("1","a",old)
        service.read_state.mark_read("2","a",old)
        def current(x_user:int=Header(1)):return {"id":x_user}
        auth=SimpleNamespace(db=db,current_user=current)
        app=FastAPI();recipient=lambda user:str(user["id"]);policy=lambda actor,r,action:actor["id"]==1
        clock=lambda:now
        assert install_notification_retention(app,auth,recipient_for=recipient,authorize=policy,clock=clock)
        assert not install_notification_retention(app,auth,recipient_for=recipient,authorize=policy,clock=clock)
        with pytest.raises(ValueError):install_notification_retention(app,auth,recipient_for=recipient,authorize=policy,clock=clock,min_age_seconds=0)
        c=TestClient(app);p="/api/account/notification-retention";body={"cutoff":int((now-timedelta(days=2)).timestamp()),"limit":10}
        assert c.post(p+"/preview",json={**body,"cutoff":int(now.timestamp())}).status_code==422
        assert c.post(p+"/preview",json=body,headers={"X-User":"2"}).status_code==403
        preview=c.post(p+"/preview",json=body)
        assert preview.status_code==200,preview.text
        assert preview.headers["cache-control"]=="private, no-store"
        assert preview.json()["selected"]==1
        commit={**body,"version":preview.json()["version"],"confirmed":True}
        assert c.post(p+"/prune",json={**commit,"confirmed":False}).status_code==403
        service.read_state.mark_unread("1","a")
        assert c.post(p+"/prune",json=commit).status_code==409
        service.read_state.mark_read("1","a",old)
        version=c.post(p+"/preview",json=body).json()["version"]
        result=c.post(p+"/prune",json={**commit,"version":version})
        assert result.status_code==200,result.text
        assert result.json()["removed"]==1
        assert service.get("1","a") is None
        assert service.get("1","b") is not None and service.get("2","a") is not None
    finally:db.dispose()
