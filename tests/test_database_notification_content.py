import pytest
from datetime import datetime,timezone
from types import SimpleNamespace
from sqlalchemy.exc import IntegrityError
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.notification_read_state import InboxReadRow,inbox_delete_read
from pyweb.database_notifications import DatabaseNotifications,NotificationContent
from pyweb.notification_content_api import notification_content_router

def test_database_notifications(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"notifications.db"))
    try:
        InboxReadRow.__table__.create(db.engine);NotificationContent.__table__.create(db.engine)
        store=DatabaseNotifications(db)
        store.send_many([("1","a","orders",{"title":"Order ready"}),("1","b","orders",{"title":"Another"}),("2","a","orders",{"title":"Private"})])
        assert store.read_state.inbox_counts("1")=={"total":2,"read":0,"unread":2}
        assert store.get("1","a")["payload"]=={"title":"Order ready"}
        assert store.page("1",limit=1)["next"]=="a"
        assert "payload" not in store.page("1")["data"][0]
        with pytest.raises(IntegrityError):
            store.send_many([("1","new","orders",{}),("1","a","orders",{})])
        assert store.get("1","new") is None
        assert store.read_state.get("1","new") is None
        with pytest.raises(ValueError):store.send("1","x","orders",{"bad":"a"*17000})
        app=FastAPI()
        def current(x_user:int=Header(1)):return {"id":x_user}
        app.include_router(notification_content_router(SimpleNamespace(db=db,current_user=current),recipient_for=lambda user:str(user["id"]),authorize=lambda user,r,a:user["id"]!=3))
        c=TestClient(app);p="/account/notification-content"
        assert c.get(p+"/detail?notification_id=a").json()["payload"]["title"]=="Order ready"
        assert c.get(p+"/detail?notification_id=a",headers={"X-User":"2"}).json()["payload"]["title"]=="Private"
        assert c.get(p+"/detail?notification_id=b",headers={"X-User":"2"}).status_code==404
        assert c.get(p,headers={"X-User":"3"}).status_code==403
        assert c.get(p).headers["cache-control"]=="private, no-store"
        store.read_state.mark_read("1","a",datetime.now(timezone.utc))
        assert len(store.page("1",state="read")["data"])==1
        assert inbox_delete_read(store.read_state,"1",["a"],actor=1,authorize=lambda *_:True,confirmed=True)==1
        assert store.get("1","a") is None
    finally:db.dispose()
