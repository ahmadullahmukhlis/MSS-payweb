import json
import time
import pytest
from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import User
from pyweb.personal_tokens import PersonalTokens, PersonalToken
from pyweb.personal_token_lifecycle_api import personal_token_lifecycle_router
from pyweb.security import digest

P="/account/personal-token-lifecycle"
A="a"*32
B="b"*32
C="c"*32
OLD="personal_"+"x"*43

@pytest.fixture
def client():
    db=Database("sqlite:///:memory:")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,PersonalToken.__table__])
    now=int(time.time())
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
        s.flush()
        s.add_all([
            PersonalToken(id=A,owner=1,digest=digest(OLD),name="Live",abilities=json.dumps(["read","write"]),expires=now+300,last_used=now),
            PersonalToken(id=B,owner=1,digest="b"*64,name="Expired",abilities='["read"]',expires=now-1),
            PersonalToken(id=C,owner=2,digest="c"*64,name="Other",abilities='["read"]',expires=now-1),
        ])
    service=PersonalTokens(db,["read","write","admin"],lambda user,action,abilities:True)
    def current(x_user:int=Header(1)):return {"id":x_user}
    def recent(x_user:int=Header(1),x_confirmed:str=Header("")):
        if x_confirmed!="yes":raise HTTPException(403,"Confirmation required")
        return {"id":x_user}
    app=FastAPI()
    app.include_router(personal_token_lifecycle_router(service,current,recent))
    app.get("/protected")(lambda user=__import__("fastapi").Depends(service.require("write")):user)
    with TestClient(app) as c:yield c
    db.dispose()

H={"X-Confirmed":"yes"}

def test_inventory(client):
    assert [r["id"] for r in client.get(P+"/inventory?state=active").json()["data"]]==[A]
    assert [r["id"] for r in client.get(P+"/inventory?state=expired").json()["data"]]==[B]
    assert [r["id"] for r in client.get(P+"/inventory?usage=used").json()["data"]]==[A]
    assert [r["id"] for r in client.get(P+"/inventory?usage=unused").json()["data"]]==[B]
    assert client.get(P+"/inventory?limit=1").json()["next_after"]==A

def test_counts_selection_detail(client):
    assert client.get(P+"/counts").json()=={"total":2,"unexpired":1,"expired":1,"unused":1,"used":1}
    result=client.post(P+"/selection",json={"identities":[A,C]})
    assert result.json()["unavailable"]==1
    assert result.json()["data"][0]["id"]==A
    assert client.get(P+"/tokens/"+C).status_code==404
    assert "digest" not in client.get(P+"/tokens/"+A).text

def test_rename_confirmation(client):
    path=P+"/tokens/"+A+"/name"
    assert client.patch(path,json={"name":"New"}).status_code==403
    assert client.patch(path,json={"name":"New"},headers=H).status_code==200
    assert client.get(P+"/tokens/"+A).json()["name"]=="New"
    assert client.patch(path,json={"name":" "},headers=H).status_code==422

def test_narrow_and_rotate(client):
    path=P+"/tokens/"+A
    assert client.put(path+"/abilities",json={"abilities":["admin"]},headers=H).status_code==403
    assert client.put(path+"/abilities",json={"abilities":["read"]},headers=H).status_code==200
    assert client.get("/protected",headers={"Authorization":"Bearer "+OLD}).status_code==403
    before=client.get(path).json()["expires"]
    result=client.post(path+"/rotate",json={"abilities":["read"],"ttl":99999},headers=H)
    assert result.status_code==201
    assert result.json()["expires"]<=before
    assert client.get(path).status_code==404
    assert client.get(P+"/tokens/"+result.json()["id"]).status_code==200

def test_atomic_and_expired_revocation(client):
    result=client.post(P+"/revoke-selection",json={"identities":[A,C],"confirmed":True},headers=H)
    assert result.status_code==404
    assert client.get(P+"/tokens/"+A).status_code==200
    assert client.post(P+"/revoke-expired",json={"confirmed":True},headers=H).json()=={"revoked":1}
    assert client.get(P+"/tokens/"+C,headers={"X-User":"2"}).status_code==200
    assert client.post(P+"/revoke-selection",json={"identities":[A],"confirmed":True},headers=H).json()=={"revoked":1}
