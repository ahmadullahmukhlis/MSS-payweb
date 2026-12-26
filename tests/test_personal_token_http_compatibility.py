import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb.auth import User
from pyweb.database import Database
from pyweb.personal_tokens import PersonalTokens,PersonalToken
from pyweb.personal_token_routes import personal_token_router

P="/account/personal-tokens"
@pytest.fixture
def client():
    db=Database("sqlite://")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,PersonalToken.__table__])
    with db.transaction() as s:s.add(User(id=1,email="owner@example.test",password_hash="unused"))
    def current(x_user:str=Header("")):
        if x_user!="1":raise HTTPException(401)
        return {"id":1}
    app=FastAPI()
    app.include_router(personal_token_router(PersonalTokens(db,["read","write"],lambda *a:True),current,current))
    with TestClient(app) as c:yield c
    db.dispose()

def test_legacy_header_and_vary(client):
    h={"X-User":"1"}
    issued=client.post(P,json={"name":"CLI","abilities":["read"]},headers=h)
    assert issued.status_code==201
    for response in (issued,client.get(P,headers=h),client.get(P+"/abilities",headers=h),client.get(P),client.delete(P+"/"+issued.json()["id"],headers=h)):
        assert response.headers["cache-control"]=="no-store"
        assert set(x.strip().lower() for x in response.headers["vary"].split(","))>={"authorization","cookie"}

@pytest.mark.parametrize("data",[{"name":"CLI","abilities":["read","read"]},{"name":" ","abilities":["read"]},{"name":"CLI","abilities":["READ"]},{"name":"CLI","abilities":["read"],"ttl":True}])
def test_strict_payload(client,data):
    res=client.post(P,json=data,headers={"X-User":"1"})
    assert res.status_code==422 and res.headers["cache-control"]=="no-store"
    assert all("input" not in e for e in res.json()["detail"])

def test_cursor_contract(client):
    assert client.get(P+"?after=bad",headers={"X-User":"1"}).status_code==422
