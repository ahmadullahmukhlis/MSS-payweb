import time
from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import User,Token
from pyweb.accounts import AccountState,AccountAction
from pyweb.security import BrowserSession
from pyweb.recovery import RecoveryCode
from pyweb.account_security_api import install_account_security

P="/api/account/security"
H={"X-Recent":"yes"}
@pytest.fixture
def client():
    db=Database("sqlite:///:memory:")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,Token.__table__,AccountState.__table__,AccountAction.__table__,BrowserSession.__table__,RecoveryCode.__table__])
    now=int(time.time())
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
        s.flush()
        s.add(AccountState(user_id=1,verified=1,mfa_secret="encrypted",last_step=-1))
        s.add(RecoveryCode(user_id=1,digest="f"*64))
        s.add_all([AccountAction(user_id=1,digest="a"*64,purpose="reset-password",expires=now+300),AccountAction(user_id=1,digest="b"*64,purpose="verify-email",expires=now-1),AccountAction(user_id=1,digest="c"*64,purpose="verify-email",expires=now-2),AccountAction(user_id=2,digest="d"*64,purpose="reset-password",expires=now+300)])
        s.add(Token(user_id=1,digest="e"*64,expires=now+300))
        s.add(BrowserSession(user_id=1,digest="a"*64,csrf="e"*64,expires=now-1))
    def current(x_user:int=Header(1)):return {"id":x_user}
    def recent(x_user:int=Header(1),x_recent:str=Header("")):
        if x_recent!="yes":raise HTTPException(403,"Confirmation required")
        return {"id":x_user}
    app=FastAPI();auth=SimpleNamespace(db=db,current_user=current,recent_user=recent)
    assert install_account_security(app,auth)
    assert not install_account_security(app,auth)
    with TestClient(app) as c:yield c
    db.dispose()

def test_overview(client):
    response=client.get(P+"/overview")
    assert response.status_code==200
    assert response.headers["cache-control"]=="private, no-store"
    data=response.json()
    assert data["email_verified"] and data["mfa_enabled"]
    assert data["recovery_status"]=="low"
    assert data["bearer_tokens"]=={"active":1,"expired":0}
    assert data["browser_sessions"]=={"active":0,"expired":1}
    assert data["actions"]["reset-password"]=={"pending":1,"expired":0}
    assert client.get(P+"/overview",headers={"X-User":"2"}).json()["recovery_status"]=="not_enrolled"
    assert "encrypted" not in response.text and "digest" not in response.text

def test_action_inventory(client):
    assert client.get(P+"/actions/counts").json()["verify-email"]=={"pending":0,"expired":2}
    result=client.get(P+"/actions/verify-email?state=expired&limit=1").json()
    assert result["truncated"] and len(result["expirations"])==1
    assert client.get(P+"/actions/verify-email").json()["expirations"]==[]
    assert client.get(P+"/actions/unknown").status_code==422

def test_cancel_and_prune(client):
    data={"purposes":["reset-password"],"confirmed":True}
    assert client.post(P+"/actions/cancel",json=data).status_code==403
    assert client.post(P+"/actions/cancel",json={**data,"confirmed":False},headers=H).status_code==403
    assert client.post(P+"/actions/cancel",json=data,headers=H).json()=={"cancelled":1}
    assert client.get(P+"/actions/counts",headers={"X-User":"2"}).json()["reset-password"]["pending"]==1
    assert client.post(P+"/actions/prune",json={"limit":1},headers=H).json()=={"removed":1,"more":True}
    assert client.post(P+"/actions/prune",json={"limit":1},headers=H).json()=={"removed":1,"more":False}
