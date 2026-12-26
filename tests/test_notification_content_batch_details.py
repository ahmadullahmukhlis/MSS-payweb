from types import SimpleNamespace
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.database_notifications import DatabaseNotifications,NotificationContent
from pyweb.notification_read_state import InboxReadRow
from pyweb.notification_content_api import notification_content_router
from datetime import datetime,timezone
import pytest

def test_notification_content_batch_and_topic_filter(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"content.db"))
    try:
        InboxReadRow.__table__.create(db.engine);NotificationContent.__table__.create(db.engine)
        store=DatabaseNotifications(db)
        store.send_many([("1","a","orders",{"x":1}),("1","b","news",{"x":2}),("2","a","orders",{"x":3})])
        store.read_state.mark_read("1","a",datetime.now(timezone.utc))
        store.read_state.create("1","legacy",datetime.now(timezone.utc))
        assert store.counts("1")=={"read":1,"unread":1,"total":2}
        assert store.counts("1",topic="orders")=={"read":1,"unread":0,"total":1}
        assert [r["notification_id"] for r in store.page("1",topic="news")["data"]]==["b"]
        assert [r["notification_id"] for r in store.get_many("1",["b","a"])]==["b","a"]
        with pytest.raises(ValueError):store.get_many("1",["a","b"],max_total=4)
        with pytest.raises(LookupError):store.get_many("1",["a","legacy"])
        def current(x_user:int=Header(1)):return {"id":x_user}
        app=FastAPI();app.include_router(notification_content_router(SimpleNamespace(db=db,current_user=current),recipient_for=lambda u:str(u["id"]),authorize=lambda u,r,a:u["id"]!=3))
        c=TestClient(app);p="/account/notification-content"
        assert c.get(p+"/counts?topic=orders").json()["total"]==1
        assert c.post(p+"/details",json={"ids":["b","a"]}).json()["data"][0]["payload"]=={"x":2}
        assert c.post(p+"/details",json={"ids":["a","b"]},headers={"X-User":"2"}).status_code==404
        assert c.post(p+"/details",json={"ids":["a","a"]}).status_code==422
        assert c.post(p+"/details",json={"ids":["a"]},headers={"X-User":"3"}).status_code==403
        assert c.get(p+"?topic=bad%20topic").status_code==422
        assert c.get(p+"/counts").headers["cache-control"]=="private, no-store"
    finally:db.dispose()
