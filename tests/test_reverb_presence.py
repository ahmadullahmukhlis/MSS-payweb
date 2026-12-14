from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.broadcast_shared_presence import Presence,PresenceMember
from pyweb.reverb_presence import presence_router
def test_presence_owner_and_channel_policy(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"presence.db"));PresenceMember.__table__.create(db.engine)
    service=Presence(db,lambda user,channel,subject:channel=="room" and user>0)
    app=FastAPI()
    def current(x_user:int=Header(0)):return x_user
    app.include_router(presence_router(service,current,lambda u:str(u)))
    try:
        with TestClient(app) as c:
            path="/broadcast/presence/room";one={"X-User":"1"};two={"X-User":"2"}
            assert c.post(path).status_code==403
            conn=c.post(path,headers=one).json()["connection"]
            assert c.put(path,headers=two,json={"connection":conn}).status_code==403
            assert c.put(path,headers=one,json={"connection":conn}).status_code==200
            assert c.get(path,headers=two).json()["members"]==["1"]
            assert c.request("DELETE",path,headers=two,json={"connection":conn}).status_code==204
            assert c.get(path,headers=one).json()["members"]==["1"]
            assert c.request("DELETE",path,headers=one,json={"connection":conn}).status_code==204
            assert c.get(path,headers=one).json()["members"]==[]
    finally:db.engine.dispose()
