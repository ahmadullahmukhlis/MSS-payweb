import time
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth,User,Token
from pyweb.database import Database
from pyweb.accounts import AccountState,AccountAction
from pyweb.recovery import RecoveryCode
from pyweb.security import BrowserSession,digest

class Limiter:
    def __init__(self,allowed=True):
        self.allowed=allowed;self.keys=[]
    def allow(self,key):
        self.keys.append(key);return self.allowed
    def retry_after(self,key):return 12

RAW="a"*43
PASSWORD="example-secret-password"
DATA={"email":"user@example.test","password":PASSWORD}
@pytest.fixture
def setup():
    db=Database("sqlite:///:memory:")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,Token.__table__,AccountState.__table__,AccountAction.__table__,RecoveryCode.__table__,BrowserSession.__table__])
    auth=Auth(db,secure_cookies=False,spa_sessions=True)
    with db.transaction() as s:
        s.add(User(id=1,email=DATA["email"],password_hash=auth.hasher.hash(PASSWORD)))
        s.flush()
        s.add(Token(digest=digest(RAW),user_id=1,expires=int(time.time())+300))
    app=FastAPI();app.include_router(auth.router)
    with TestClient(app) as client:yield client,auth
    db.dispose()

def test_bearer_contract(setup):
    c,a=setup
    response=c.get("/auth/me",headers={"Authorization":"Bearer "+RAW})
    assert response.status_code==200
    assert response.headers["cache-control"]=="no-store"
    for headers in ([("Authorization","Bearer "+RAW),("Authorization","Bearer "+RAW)],
                    [("Authorization","Bearer  "+RAW)], [("Authorization","Bearer short")],
                    [("Authorization","Bearer "+"z"*43)]):
        rejected=c.get("/auth/me",headers=headers)
        assert rejected.status_code==401
        assert rejected.headers["www-authenticate"]=="Bearer"
        assert rejected.headers["cache-control"]=="no-store"

def test_login_shared_account_budget(setup):
    c,a=setup
    limiter=Limiter(False);a.account_limiter=limiter
    for path in ("/auth/login","/auth/session/login"):
        result=c.post(path,json={**DATA,"email":"USER@example.test"})
        assert result.status_code==429
        assert result.headers["retry-after"]=="12"
    assert limiter.keys[0]==limiter.keys[1]
    assert "user@example.test" not in limiter.keys[0]

def test_ip_limiter_fails_closed(setup):
    c,a=setup
    a.limiter=Limiter("truthy")
    response=c.post("/auth/login",json=DATA)
    assert response.status_code==429
    assert response.headers["retry-after"]=="12"

@pytest.mark.parametrize("path,payload",[
    ("/auth/mfa/enroll/start",{"password":PASSWORD}),
    ("/auth/mfa/enroll/confirm",{"password":PASSWORD,"otp":"123456","enrollment_token":"example"}),
    ("/auth/mfa/recovery/rotate",{"password":PASSWORD,"otp":"123456"}),
])
def test_mfa_account_budget(setup,path,payload):
    c,a=setup
    a.account_limiter=Limiter(False)
    res=c.post(path,json=payload,headers={"Authorization":"Bearer "+RAW})
    assert res.status_code==429
    assert res.headers["retry-after"]=="12"

def test_credentials_not_echoed(setup):
    c,a=setup
    res=c.post("/auth/login",json={"email":"bad","password":PASSWORD})
    assert res.status_code==422
    assert PASSWORD not in res.text
    assert all("input" not in error for error in res.json()["detail"])
    assert res.headers["cache-control"]=="no-store"

def test_no_cookie_fallback_after_invalid_bearer(setup):
    c,a=setup
    assert c.post("/auth/session/login",json=DATA).status_code==200
    assert c.get("/auth/me").status_code==200
    assert c.get("/auth/me",headers={"Authorization":"Bearer short"}).status_code==401
