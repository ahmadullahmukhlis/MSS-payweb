import time
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth, User, Token
from pyweb.accounts import AccountState
from pyweb.security import BrowserSession
from sqlalchemy import select


def test_remember_browser_session():
    db=Database("sqlite://")
    for model in (User,Token,AccountState,BrowserSession):
        model.__table__.create(db.engine)
    auth=Auth(db,secure_cookies=True)
    app=FastAPI()
    app.include_router(auth.router)
    client=TestClient(app,base_url="https://testserver")
    data={"email":"remember@example.org","password":"original-password-123"}
    assert client.post("/auth/register",json=data).status_code==201
    ordinary=client.post("/auth/session/login",json=data)
    assert ordinary.status_code==200
    assert "max-age" not in ordinary.headers["set-cookie"].lower()
    assert "httponly" in ordinary.headers["set-cookie"].lower()
    assert "secure" in ordinary.headers["set-cookie"].lower()
    assert "samesite=strict" in ordinary.headers["set-cookie"].lower()
    assert client.post("/auth/session/login",json={**data,"remember":"true"}).status_code==422
    remembered=client.post("/auth/session/login",json={**data,"remember":True})
    assert remembered.status_code==200
    assert "Max-Age=2592000" in remembered.headers["set-cookie"]
    with db.transaction() as session:
        rows=session.scalars(select(BrowserSession)).all()
        assert len(rows)==1
        assert 2591990<=rows[0].expires-int(time.time())<=2592000
    assert client.get("/auth/session/me").status_code==200
    assert client.post("/auth/session/logout").status_code==403
    assert client.post("/auth/session/logout",headers={"X-CSRF-Token":remembered.json()["csrf_token"]}).status_code==204
    assert client.get("/auth/session/me").status_code==401
    db.engine.dispose()
