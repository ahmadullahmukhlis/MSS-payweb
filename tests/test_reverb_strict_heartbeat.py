from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.broadcast_shared_presence import Presence,PresenceMember
from pyweb.reverb_presence import presence_router

def test_heartbeat_cannot_join_or_revive(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"presence.db"))
    PresenceMember.__table__.create(db.engine)
    clock=[100]
    service=Presence(db,lambda u,c,s:u>0,clock=lambda:clock[0])
    app=FastAPI()
    def user(x_user:int=Header(0)):return x_user
    app.include_router(presence_router(service,user,lambda u:str(u),ttl=10))
    try:
        with TestClient(app) as c:
            path="/broadcast/presence/room";h={"x-user":"1"}
            assert c.put(path,headers=h,json={"connection":"a"*32}).status_code==403
            conn=c.post(path,headers=h).json()["connection"]
            clock[0]=105
            assert c.put(path,headers=h,json={"connection":conn}).status_code==200
            clock[0]=115
            assert c.put(path,headers=h,json={"connection":conn}).status_code==403
            assert c.get(path,headers=h).json()=={"members":[]}
            assert c.post(path,headers=h).json()["connection"]!=conn
    finally:db.engine.dispose()
