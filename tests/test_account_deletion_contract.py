import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pyweb import Database
from pyweb.auth import Auth,User,Token
from pyweb.accounts import AccountState,AccountAction
from pyweb.security import BrowserSession
from pyweb.recovery import RecoveryCode
from pyweb.teams import Team,TeamMember,TeamInvite,Teams
from pyweb.fortify import DeleteAccount
from pyweb.fortify_install import install_fortify

def test_requires_explicit_confirmation():
    with pytest.raises(ValidationError):
        DeleteAccount(password="valid-password-123",confirmation="delete")

def test_account_deletion_blocks_owned_team_and_revokes_login():
    db=Database("sqlite://")
    for model in (User,Token,AccountState,AccountAction,BrowserSession,RecoveryCode,Team,TeamMember,TeamInvite):
        model.__table__.create(db.engine)
    auth=Auth(db,secure_cookies=False)
    app=FastAPI()
    app.include_router(auth.router)
    install_fortify(app,auth)
    client=TestClient(app)
    password="valid-password-123"
    registered=client.post("/auth/register",json={"email":"owner@example.org","password":password})
    assert registered.status_code==201
    headers={"Authorization":"Bearer "+registered.json()["access_token"]}
    uid=client.get("/auth/me",headers=headers).json()["id"]
    teams=Teams(db)
    team=teams.create(uid,"Protected team")
    path="/api/account/profile/delete"
    assert client.post(path,headers=headers,json={"password":password,"confirmation":"DELETE"}).status_code==409
    assert client.get("/auth/me",headers=headers).status_code==200
    teams.delete(team["id"],uid)
    assert client.post(path,headers=headers,json={"password":"wrong-password-123","confirmation":"DELETE"}).status_code==401
    result=client.post(path,headers=headers,json={"password":password,"confirmation":"DELETE"})
    assert result.status_code==200
    assert result.json()["deleted"] is True
    assert client.get("/auth/me",headers=headers).status_code==401
    db.engine.dispose()
