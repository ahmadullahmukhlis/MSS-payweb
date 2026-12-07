from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth,User,Token
from pyweb.accounts import AccountState,AccountAction
from pyweb.security import BrowserSession
from pyweb.recovery import RecoveryCode
from pyweb.fortify import fortify_router,verified_dependency

class Limiter:
    def allow(self,key):return True

def test_account_workflows():
    db=Database("sqlite://")
    for model in (User,Token,AccountState,AccountAction,BrowserSession,RecoveryCode):
        model.__table__.create(db.engine)
    auth=Auth(db,secure_cookies=False)
    delivered=[]
    app=FastAPI()
    app.include_router(auth.router)
    app.include_router(fortify_router(auth,lambda *args:delivered.append(args),limiter=Limiter()))
    @app.get("/verified")
    def verified(user=Depends(verified_dependency(auth))):return user
    client=TestClient(app)
    credentials={"email":"user@example.org","password":"original-password-123"}
    token=client.post("/auth/register",json=credentials).json()["access_token"]
    headers={"Authorization":"Bearer "+token}
    assert client.get("/verified",headers=headers).status_code==403
    assert client.post("/account/email/send",headers=headers).status_code==202
    email,purpose,action=delivered.pop()
    assert purpose=="verify-email"
    assert client.post("/account/email/verify",json={"token":action}).status_code==200
    assert client.post("/account/email/verify",json={"token":action}).status_code==400
    assert client.get("/verified",headers=headers).status_code==200
    unknown=client.post("/account/password/forgot",json={"email":"unknown@example.org"})
    known=client.post("/account/password/forgot",json={"email":email})
    assert unknown.json()==known.json()
    action=delivered.pop()[2]
    reset={"token":action,"password":"replacement-password-123","password_confirmation":"replacement-password-123"}
    assert client.post("/account/password/reset",json=reset).status_code==200
    assert client.get("/auth/me",headers=headers).status_code==401
    assert client.post("/account/password/reset",json=reset).status_code==400
    assert client.post("/auth/login",json={"email":email,"password":reset["password"]}).status_code==200
    db.engine.dispose()
