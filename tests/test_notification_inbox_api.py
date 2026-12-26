from datetime import datetime,timezone
from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.notification_read_state import InboxReadStore,InboxReadRow
from pyweb.notification_inbox_api import install_notification_inbox

@pytest.fixture
def client(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"inbox.db"))
    InboxReadRow.__table__.create(db.engine)
    store=InboxReadStore(db);now=datetime.now(timezone.utc)
    for recipient,key in [("1","a"),("1","b"),("2","c")]:store.create(recipient,key,now)
    def current(x_user:int=Header(1)):return {"id":x_user}
    resolver=lambda user:str(user["id"])
    policy=lambda user,recipient,action:user["id"]!=3
    app=FastAPI();auth=SimpleNamespace(db=db,current_user=current)
    assert install_notification_inbox(app,auth,recipient_for=resolver,authorize=policy)
    assert not install_notification_inbox(app,auth,recipient_for=resolver,authorize=policy)
    yield TestClient(app)
    db.dispose()

def test_owner_scoped_pages_and_actions(client):
    p="/api/account/notifications"
    assert client.get(p+"/counts").json()=={"total":2,"read":0,"unread":2}
    first=client.get(p+"?limit=1").json()
    assert first["next"]=="a" and first["data"][0]["notification_id"]=="a"
    assert client.get(p+"?after=a").json()["data"][0]["notification_id"]=="b"
    assert client.post(p+"/read",json={"ids":["a","c"]}).status_code==409
    assert client.get(p+"/counts").json()["unread"]==2
    assert client.post(p+"/read",json={"ids":["a"]}).json()=={"changed":1}
    assert client.get(p+"?state=read").json()["data"][0]["notification_id"]=="a"
    assert client.post(p+"/delete-read",json={"ids":["a"],"confirmed":False}).status_code==403
    assert client.post(p+"/unread",json={"ids":["a"]}).json()=={"changed":1}
    assert client.post(p+"/read",json={"ids":["a"]}).json()=={"changed":1}
    assert client.post(p+"/delete-read",json={"ids":["a"],"confirmed":True}).json()=={"removed":1}
    assert client.get(p+"/counts",headers={"X-User":"2"}).json()["unread"]==1
    assert client.get(p,headers={"X-User":"3"}).status_code==403
    assert client.post(p+"/read",json={"ids":["b","b"]}).status_code==422
    assert "no-store" in client.get(p).headers["cache-control"]
