from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User,Token
from pyweb.security import BrowserSession
from pyweb.accounts import AccountState

def test_cookie_rotation_admission(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"session.db"))
    try:
        for model in (User,Token,AccountState,BrowserSession):model.__table__.create(db.engine)
        app=FastAPI();app.include_router(Auth(db,spa_sessions=True,secure_cookies=False).router)
        c=TestClient(app);data={"email":"one@example.test","password":"example-password-123"}
        response=c.post("/auth/session/register",json=data)
        assert response.status_code==201,response.text
        raw=c.cookies.get("pyweb_session");csrf=response.json()["csrf_token"]
        duplicate={"Cookie":f"pyweb_session={raw}; pyweb_session={raw}"}
        assert c.post("/auth/session/login",json=data,headers=duplicate).status_code==401
        assert c.post("/auth/session/register",json={**data,"email":"two@example.test"},headers=duplicate).status_code==401
        assert c.get("/auth/session/me",headers={"Authorization":"Bearer "+"a"*43}).status_code==401
        assert c.post("/auth/session/logout",headers={"Authorization":"Bearer "+"a"*43,"X-CSRF-Token":csrf}).status_code==401
        assert c.get("/auth/me",headers={"Cookie":"pyweb_session"}).status_code==401
        assert c.get("/auth/session/me").status_code==200
        assert c.post("/auth/session/login",json=data).status_code==200
        assert c.cookies.get("pyweb_session")!=raw
        assert c.get("/auth/session/me",headers={"Cookie":"pyweb_session="+raw}).status_code==401
    finally:db.dispose()
