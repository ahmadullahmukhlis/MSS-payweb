from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb.auth import User
from pyweb.database import Database
from pyweb.passkeys import Passkeys,Passkey,Ceremony
from pyweb.passkey_management import install_passkey_management
P="/api/account/passkeys"
H={"X-Confirmed":"yes"}
@pytest.fixture
def client():
    db=Database("sqlite://")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,Passkey.__table__,Ceremony.__table__])
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
        s.flush()
        s.add_all([Passkey(id=k,user_id=uid,public_key=b"key",sign_count=0) for k,uid in (("a",1),("b",1),("c",2))])
    def current(x_user:int=Header(1)):return {"id":x_user}
    def recent(x_user:int=Header(1),x_confirmed:str=Header("")):
        if x_confirmed!="yes":raise HTTPException(403)
        return {"id":x_user}
    auth=SimpleNamespace(db=db,current_user=current,recent_user=recent)
    service=Passkeys(db,"localhost","http://localhost",backend=object())
    service._start(1,"login");service._start(1,"register");service._start(2,"login")
    app=FastAPI()
    assert install_passkey_management(app,auth,service)
    assert not install_passkey_management(app,auth,service)
    with TestClient(app) as c:yield c
    db.dispose()

def test_owner_inventory(client):
    assert client.get(P+"?limit=1").json()=={"data":[{"id":"a"}],"next_after":"a"}
    assert client.get(P+"/status").json()=={"count":2}
    assert client.get(P+"/keys/c").status_code==404
    assert client.get(P+"/keys/c",headers={"X-User":"2"}).json()=={"id":"c"}
    assert client.get(P+"/ceremonies").json()=={"register":1,"login":1}

def test_cancel_and_revoke(client):
    data={"keys":["a","c"],"confirmed":True}
    assert client.post(P+"/revoke-selection",json=data,headers=H).status_code==409
    assert client.get(P+"/status").json()=={"count":2}
    assert client.post(P+"/revoke-selection",json={"keys":["a"],"confirmed":True}).status_code==403
    assert client.post(P+"/revoke-selection",json={"keys":["a","a"],"confirmed":True},headers=H).status_code==422
    assert client.post(P+"/revoke-selection",json={"keys":["a"],"confirmed":True},headers=H).json()=={"revoked":1}
    assert client.get(P+"/ceremonies").json()=={"register":1,"login":0}
    assert client.post(P+"/ceremonies/register/cancel",json={"confirmed":True},headers=H).json()=={"cancelled":1}
    assert client.get(P+"/ceremonies",headers={"X-User":"2"}).json()=={"register":0,"login":1}
