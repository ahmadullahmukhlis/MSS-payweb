import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.security import BrowserSession

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"restore.db"))
    for model in (User,BrowserSession):model.__table__.create(db.engine)
    auth=Auth(db,secure_cookies=False,spa_sessions=True)
    app=FastAPI();app.include_router(auth.router)
    with TestClient(app) as client:yield db,auth,client
    db.dispose()

def test_snapshot_restores_same_cookie(setup):
    db,auth,c=setup
    assert c.get("/auth/session/restore").status_code==401
    result=c.post("/auth/session/register",json={"email":"owner@example.test","password":"original-password-123"})
    assert result.status_code==201,result.text
    csrf=result.json()["csrf_token"]
    snapshot=c.get("/auth/session/restore")
    assert snapshot.status_code==200
    assert snapshot.json()["user"]["email"]=="owner@example.test"
    assert snapshot.json()["csrf_token"]==csrf
    assert snapshot.json()["expires"]>0
    assert "no-store" in snapshot.headers["cache-control"]
    assert "cookie" in snapshot.headers["vary"].lower()
    assert "set-cookie" not in snapshot.headers
    assert c.get("/auth/session/restore",headers={"Authorization":"Bearer "+"a"*43}).status_code==401
    assert c.post("/auth/session/logout",headers={"X-CSRF-Token":csrf}).status_code==204
    assert c.get("/auth/session/restore").status_code==401

def test_spa_disabled(setup):
    db,_,_=setup
    app=FastAPI();app.include_router(Auth(db,spa_sessions=False).router)
    assert TestClient(app).get("/auth/session/restore").status_code==404
