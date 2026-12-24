from types import SimpleNamespace
from contextlib import contextmanager
import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.broadcast_shared_presence import Presence,PresenceMember
from pyweb.reverb_reports_api import reports_router

class DB:
    def __init__(self):
        from sqlalchemy.pool import StaticPool
        self.engine=create_engine("sqlite://",poolclass=StaticPool,connect_args={"check_same_thread":False})
        PresenceMember.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():yield s

class Service(Presence):
    def __init__(self,authorize):
        self.db=DB()
        self.authorize=authorize
        self.clock=lambda:100

def client(service):
    app=FastAPI()
    def current(x_user:int=Header(0)):
        if not x_user:raise HTTPException(401)
        return x_user
    app.include_router(reports_router(service,current,lambda user:"subject-"+str(user)))
    return TestClient(app)

def test_fleet_counts_and_capacity():
    seen=[]
    service=Service(lambda u,c,s:seen.append((u,c,s)) or True)
    try:
        with client(service) as c:
            h={"X-User":"1"}
            params=[("channels","a"),("channels","b")]
            path="/broadcast/presence-reports/fleet/"
            response=c.get(path+"counts",params=params,headers=h)
            assert response.status_code==200
            assert response.headers["cache-control"]=="private, no-store"
            assert response.json()=={"a":{"members":0,"connections":0},"b":{"members":0,"connections":0}}
            assert seen==[(1,"a","subject-1"),(1,"b","subject-1")]
            report=c.get(path+"capacity",params=params,headers=h).json()
            assert report["ready"] and report["connections"]==0
            assert report["channels"]["a"]["member_remaining"]==100
    finally:service.db.engine.dispose()

def test_denial_and_invalid_inventory():
    service=Service(lambda u,c,s:c=="a")
    try:
        with client(service) as c:
            h={"X-User":"1"}
            path="/broadcast/presence-reports/fleet/"
            assert c.get(path+"counts",params=[("channels","a"),("channels","b")],headers=h).status_code==403
            assert c.get(path+"counts",params=[("channels","a"),("channels","a")],headers=h).status_code==422
            assert c.get(path+"capacity",params={"channels":"a","member_limit":0},headers=h).status_code==422
            assert c.get(path+"counts",params={"channels":"a"}).status_code==401
    finally:service.db.engine.dispose()
