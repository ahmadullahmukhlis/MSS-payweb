import pytest
from fastapi import FastAPI,HTTPException,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import User
from pyweb.teams import Team,TeamMember,TeamInvite
from pyweb.team_routes import team_router
def test_team_lifecycle():
    db=Database("sqlite://")
    for model in (User,Team,TeamMember,TeamInvite):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"u{i}@example.org",password_hash="unused") for i in (1,2,3)])
    class Auth:
        def current_user(self,x_user:int=Header(...)):return {"id":x_user}
    auth=Auth();auth.db=db
    app=FastAPI();sent=[]
    app.include_router(team_router(auth,lambda *args:sent.append(args)))
    c=TestClient(app)
    a={"X-User":"1"};b={"X-User":"2"};outsider={"X-User":"3"}
    tid=c.post("/teams",json={"name":"Product"},headers=a).json()["id"]
    path=f"/teams/{tid}"
    assert c.get("/teams",headers=a).json()[0]["id"]==tid
    assert c.get(path,headers=outsider).status_code==403
    assert c.patch(path,json={"name":"New"},headers=a).json()["name"]=="New"
    assert c.post(path+"/invitations",json={"email":"u2@example.org"},headers=a).status_code==202
    token=sent[-1][1]
    assert c.post("/teams/accept",json={"token":token},headers=outsider).status_code==400
    assert c.post("/teams/accept",json={"token":token},headers=b).status_code==200
    assert c.post("/teams/accept",json={"token":token},headers=b).status_code==400
    assert len(c.get(path+"/members",headers=b).json())==2
    assert c.patch(path,json={"name":"Attack"},headers=b).status_code==403
    assert c.patch(path+"/members/2",json={"role":"admin"},headers=a).status_code==200
    assert c.post(path+"/leave",headers=a).status_code==409
    assert c.post(path+"/transfer",json={"user_id":2},headers=a).status_code==200
    assert c.delete(path,headers=a).status_code==403
    assert c.delete(path+"/members/1",headers=b).status_code==200
    assert c.post(path+"/invitations",json={"email":"u3@example.org"},headers=b).status_code==202
    assert c.request("DELETE",path+"/invitations",json={"email":"u3@example.org"},headers=b).json()["revoked"]
    assert c.post("/teams/accept",json={"token":sent[-1][1]},headers=outsider).status_code==400
    assert c.delete(path,headers=b).status_code==200
    assert c.get("/teams",headers=b).json()==[]
    db.engine.dispose()
