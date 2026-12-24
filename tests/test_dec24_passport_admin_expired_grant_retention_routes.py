import time
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.passport_machine import MachineCredentials,MachineGrant
from pyweb.passport_machine_admin import MachineClientAdmin
from pyweb.passport_machine_admin_api import admin_router

PATH="/oauth/machine/admin/retention/expired"
@pytest.fixture
def service(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"machine.db"))
    MachineGrant.__table__.create(db.engine)
    now=int(time.time())
    with db.transaction() as s:
        for key,client,expires in [("a","a",0),("b","b",1),("c","a",now+3600),("d","other",0)]:
            s.add(MachineGrant(digest=key,client_id=client,scopes="read",expires=expires))
    yield MachineCredentials(db,{},None)
    db.engine.dispose()

def client(service,permit,user=1):
    app=FastAPI()
    app.include_router(admin_router(MachineClientAdmin(service,permit),lambda:user))
    return TestClient(app)

def test_preview_and_global_pruning_limit(service):
    with client(service,lambda *a:True) as c:
        p=c.get(PATH,params=[("clients","a"),("clients","b"),("limit",1)])
        assert p.status_code==200
        assert "no-store" in p.headers["cache-control"]
        assert p.json()["selected"]=={"a":1,"b":0}
        assert p.json()["removed"]==0 and p.json()["more"]
        for i in range(2):
            r=c.post(PATH,json={"clients":["a","b"],"limit":1})
            assert r.status_code==200 and r.json()["removed"]==1
    with service.db.transaction() as s:
        assert s.get(MachineGrant,"c") is not None
        assert s.get(MachineGrant,"d") is not None

def test_preview_does_not_grant_revoke(service):
    with client(service,lambda u,c,a:a=="inventory") as c:
        assert c.get(PATH,params={"clients":"a"}).status_code==200
        assert c.post(PATH,json={"clients":["a"]}).status_code==403

def test_denied_selection_and_validation(service):
    with client(service,lambda u,c,a:c=="a") as c:
        assert c.post(PATH,json={"clients":["a","b"]}).status_code==403
        assert c.post(PATH,json={"clients":["a","a"]}).status_code==422
        assert c.post(PATH,json={"clients":["a"],"limit":True}).status_code==422
    with service.db.transaction() as s:assert s.get(MachineGrant,"a") is not None
