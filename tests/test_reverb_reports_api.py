from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.broadcast_shared_presence import Presence,PresenceMember
from pyweb.reverb_reports_api import reports_router

def test_presence_report_scope(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"presence.db"));PresenceMember.__table__.create(db.engine)
    service=Presence(db,lambda u,c,s:u==1 and c=="room",clock=lambda:100)
    app=FastAPI()
    def current(x_user:int=Header(0)):return x_user
    app.include_router(reports_router(service,current,lambda u:str(u)))
    try:
        service.join(1,"room","a","1",ttl=10)
        service.join(1,"room","b","2",ttl=10)
        with TestClient(app) as c:
            root="/broadcast/presence-reports/"
            assert c.get(root+"room/count").status_code==403
            h={"x-user":"1"}
            assert c.get(root+"secret/count",headers=h).status_code==403
            assert c.get(root+"room/count",headers=h).json()=={"members":2,"connections":2}
            assert c.get(root+"room/members?limit=1",headers=h).json()=={"members":["1"],"next_after":"1"}
            assert c.get(root+"room/members?after=1",headers=h).json()["members"]==["2"]
    finally:db.engine.dispose()
