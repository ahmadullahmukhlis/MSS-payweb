import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from pyweb.auth import Auth,User,Token
from pyweb.accounts import AccountState
from pyweb.database import Database
from pyweb.security import BrowserSession

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"login.db"))
    for model in (User,Token,AccountState,BrowserSession):model.__table__.create(db.engine)
    auth=Auth(db,spa_sessions=True,secure_cookies=False)
    app=FastAPI();app.include_router(auth.router)
    c=TestClient(app)
    data={"email":"user@example.test","password":"original-password-123"}
    assert c.post("/auth/register",json=data).status_code==201
    yield db,auth,c,data
    db.dispose()

def test_login_holds_account_write_lock_before_verification(setup):
    db,auth,c,data=setup
    original=auth.hasher
    calls=[]
    class Probe:
        def verify(self,digest,password):
            with db.engine.connect() as conn:
                conn.exec_driver_sql("PRAGMA busy_timeout=0")
                try:
                    with pytest.raises(OperationalError):
                        conn.exec_driver_sql("UPDATE users SET email=email WHERE id=1")
                    calls.append(True)
                finally:conn.rollback()
            return original.verify(digest,password)
        def __getattr__(self,name):return getattr(original,name)
    auth.hasher=Probe()
    assert c.post("/auth/login",json=data).status_code==200
    assert c.post("/auth/session/login",json=data).status_code==200
    assert calls==[True,True]

def test_mixed_credentials_and_cookie_admission(setup):
    db,auth,c,data=setup
    assert c.post("/auth/login",json={**data,"otp":"123456","recovery_code":"a"*32}).status_code==401
    for endpoint in ("/auth/session/login","/auth/session/register"):
        response=c.post(endpoint,json=data,headers={"Authorization":"Bearer "+"a"*43})
        assert response.status_code==400 and "set-cookie" not in response.headers

def test_shared_registration_budget(setup):
    db,auth,c,data=setup
    keys=[]
    class Deny:
        def allow(self,key):keys.append(key);return False
    auth.account_limiter=Deny()
    for endpoint in ("/auth/register","/auth/session/register"):
        result=c.post(endpoint,json={**data,"email":"another@example.test"})
        assert result.status_code==429
    assert keys[0]==keys[1] and "another@example.test" not in keys[0]
