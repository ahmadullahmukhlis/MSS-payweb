import time
import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.passport_machine import MachineCredentials,MachineGrant,MachineClient
from pyweb.passport_machine_admin import MachineClientAdmin
from pyweb.passport_machine_admin_api import admin_router

@pytest.fixture
def credentials():
    db=Database("sqlite://")
    MachineGrant.__table__.create(db.engine)
    config=MachineClient("a"*64,frozenset({"read","write"}))
    svc=MachineCredentials(db,{"a":config,"b":config},None)
    with db.transaction() as s:
        now=int(time.time())
        s.add_all([MachineGrant(digest="a"*64,client_id="a",scopes="read",expires=now+3600),
                   MachineGrant(digest="b"*64,client_id="a",scopes="write",expires=0),
                   MachineGrant(digest="c"*64,client_id="b",scopes="write",expires=now+3600)])
    yield svc
    db.engine.dispose()

def client(credentials,authorize):
    app=FastAPI()
    def current(x_user:int=Header(0)):
        if not x_user:raise HTTPException(401)
        return x_user
    app.include_router(admin_router(MachineClientAdmin(credentials,authorize),current))
    return TestClient(app)

def test_expiry_and_scope_reports(credentials):
    with client(credentials,lambda *a:True) as c:
        params=[("clients","a"),("clients","b")]
        h={"X-User":"1"}
        path="/oauth/machine/admin/reports/"
        expiry=c.get(path+"expiry",params=params,headers=h)
        assert expiry.status_code==200
        assert "no-store" in expiry.headers["cache-control"]
        assert expiry.json()["totals"]=={"total":3,"active":2,"expired":1}
        scopes=c.get(path+"scopes",params=params,headers=h)
        assert scopes.status_code==200
        assert scopes.json()["active_tokens"]==2
        assert scopes.json()["clients"]["a"]["scopes"]=={"read":1,"write":0}

def test_denial_and_bounds(credentials):
    with client(credentials,lambda u,k,a:k=="a" and a=="inventory") as c:
        h={"X-User":"1"}
        path="/oauth/machine/admin/reports/"
        for suffix in ("expiry","scopes"):
            assert c.get(path+suffix,params=[("clients","a"),("clients","b")],headers=h).status_code==403
            assert c.get(path+suffix,params=[("clients","a"),("clients","a")],headers=h).status_code==422
            assert c.get(path+suffix,params={"clients":"a"}).status_code==401
        assert c.get(path+"scopes",params={"clients":"a","limit":0},headers=h).status_code==422

def test_async_policy_rejected(credentials):
    async def authorize(*args):
        return True
    with pytest.raises(TypeError):
        MachineClientAdmin(credentials,authorize).inventory(1,"a")
