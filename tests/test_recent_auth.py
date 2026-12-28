from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth, User, Token
from pyweb.accounts import AccountState, AccountAction
from pyweb.security import BrowserSession
from pyweb.recovery import RecoveryCode
from pyweb.fortify_install import install_fortify

class Limiter:
    def allow(self,key):return True

def test_confirmation_is_bound_to_live_credential():
    db=Database("sqlite://")
    for model in (User,Token,AccountState,AccountAction,BrowserSession,RecoveryCode):
        model.__table__.create(db.engine)
    auth=Auth(db,secure_cookies=False)
    app=FastAPI()
    app.include_router(auth.router)
    install_fortify(app,auth,limiter=Limiter(),account_limiter=Limiter(),recent_key=b"k"*32)
    @app.post("/sensitive")
    def sensitive(user=Depends(auth.recent_user)):return user
    client=TestClient(app)
    data={"email":"confirm@example.org","password":"original-password-123"}
    first=client.post("/auth/register",json=data).json()["access_token"]
    second=client.post("/auth/login",json=data).json()["access_token"]
    headers={"Authorization":"Bearer "+first}
    assert client.post("/sensitive",headers=headers).status_code==403
    assert client.post("/api/account/password/confirm",headers=headers,json={"password":"incorrect-password-123"}).status_code==401
    result=client.post("/api/account/password/confirm",headers=headers,json={"password":data["password"]})
    assert result.status_code==200
    assert result.headers["Cache-Control"]=="private, no-store"
    proof=result.json()["confirmation_token"]
    confirmed={**headers,"X-Recent-Auth":proof}
    assert client.get("/api/account/password/confirmation",headers=confirmed).json()["confirmed"]
    assert client.post("/sensitive",headers=confirmed).status_code==200
    assert client.post("/sensitive",headers={"Authorization":"Bearer "+second,"X-Recent-Auth":proof}).status_code==403
    assert client.post("/sensitive",headers={**headers,"X-Recent-Auth":proof+"x"}).status_code==403
    assert client.post("/auth/logout",headers=headers).status_code==204
    assert client.post("/sensitive",headers=confirmed).status_code==401
    db.engine.dispose()
