from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth, User, Token
from pyweb.accounts import AccountState
from pyweb.security import BrowserSession
from pyweb.teams import Team, TeamMember, TeamInvite
from pyweb.team_install import install_teams, install_teams_from_env

def test_team_install_and_invitation_lifecycle(monkeypatch):
    db=Database("sqlite://")
    for model in (User,Token,AccountState,BrowserSession,Team,TeamMember,TeamInvite):
        model.__table__.create(db.engine)
    auth=Auth(db,secure_cookies=False)
    app=FastAPI()
    app.include_router(auth.router)
    monkeypatch.setenv("PYWEB_TEAMS","false")
    assert not install_teams_from_env(app,auth)
    delivered=[]
    def deliver(email,token):
        if email=="fail@example.org":raise RuntimeError("SMTP unavailable")
        delivered.append((email,token))
    assert install_teams(app,auth,deliver=deliver)
    assert not install_teams(app,auth,deliver=deliver)
    client=TestClient(app)
    def register(email):
        result=client.post("/auth/register",json={"email":email,"password":"original-password-123"})
        assert result.status_code==201
        return {"Authorization":"Bearer "+result.json()["access_token"]}
    owner=register("owner@example.org")
    member=register("member@example.org")
    assert client.get("/api/teams/capabilities",headers=owner).json()["invitations"]
    result=client.post("/api/teams",headers=owner,json={"name":"Example team"})
    assert result.status_code==201
    path="/api/teams/"+str(result.json()["id"])
    assert client.post(path+"/invitations",headers=owner,json={"email":"fail@example.org"}).status_code==503
    assert client.get(path+"/invitations",headers=owner).json()==[]
    assert client.post(path+"/invitations",headers=owner,json={"email":"member@example.org"}).status_code==202
    entries=client.get(path+"/invitations",headers=owner).json()
    assert entries[0]["email"]=="member@example.org"
    assert "digest" not in entries[0] and "token" not in entries[0]
    assert client.post("/api/teams/accept",headers=member,json={"token":delivered[0][1]}).status_code==200
    assert client.get(path+"/invitations",headers=member).status_code==403
    assert client.get(path+"/invitations",headers=owner).json()==[]
    db.engine.dispose()
