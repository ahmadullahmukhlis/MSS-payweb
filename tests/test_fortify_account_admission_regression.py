import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pyweb.auth import Auth
from pyweb.database import Database
from pyweb.fortify import fortify_router

class Limiter:
    def __init__(self, denied=()):
        self.denied=set(denied)
        self.keys=[]
    def allow(self,key):
        self.keys.append(key)
        return key not in self.denied
    def retry_after(self,key):
        return 17

def client_for(ip=None,account=None,authenticated=True):
    auth=Auth(Database("sqlite:///:memory:"))
    def current_user():
        if not authenticated:
            raise HTTPException(401,"Authentication required",headers={"WWW-Authenticate":"Bearer"})
        return {"id":42,"email":"account@example.test"}
    auth.current_user=current_user
    app=FastAPI()
    app.include_router(fortify_router(auth, None, limiter=ip or Limiter(), account_limiter=account or Limiter()))
    return TestClient(app)

PASSWORD="sensitive-password-example"
BASE={"password":PASSWORD}

@pytest.mark.parametrize("path,action,payload",[
    ("/profile/email","profile-email",{**BASE,"email":"new@example.test"}),
    ("/password/change","password-change",{**BASE,"new_password":"different-long-password","password_confirmation":"different-long-password"}),
    ("/sessions/revoke","session-revoke",BASE),
    ("/mfa/disable","mfa-disable",BASE),
    ("/password/confirm","confirm",BASE),
])
def test_account_throttle_before_database(path,action,payload):
    account=Limiter(["account:"+action+":42"])
    response=client_for(account=account).post("/account"+path,json=payload)
    assert response.status_code==429
    assert response.headers["retry-after"]=="17"
    assert response.headers["cache-control"]=="private, no-store"
    assert account.keys==["account:"+action+":42"]

def test_ip_throttle_fails_closed():
    class UntrustedLimiter(Limiter):
        def allow(self,key): return "yes"
    response=client_for(ip=UntrustedLimiter()).post("/account/password/confirm",json=BASE)
    assert response.status_code==429
    assert response.headers["cache-control"]=="private, no-store"

def test_unauthenticated_error_keeps_challenge():
    response=client_for(authenticated=False).get("/account/status")
    assert response.status_code==401
    assert response.headers["www-authenticate"]=="Bearer"
    assert response.headers["cache-control"]=="private, no-store"

@pytest.mark.parametrize("payload",[
    {"password":"secret"},
    {**BASE,"otp":"abcdef"},
    {**BASE,"otp":123456},
    {**BASE,"recovery_code":""},
    {**BASE,"unknown":"extra-sensitive-value"},
])
def test_validation_does_not_echo_secrets(payload):
    response=client_for().post("/account/password/confirm",json=payload)
    assert response.status_code==422
    assert response.headers["cache-control"]=="private, no-store"
    assert all("input" not in error for error in response.json()["detail"])
    for value in ("extra-sensitive-value",PASSWORD,"abcdef",'"input"'):
        assert value not in response.text

def test_mail_unavailable_not_cached():
    response=client_for().post("/account/password/forgot",json={"email":"account@example.test"})
    assert response.status_code==503
    assert response.headers["cache-control"]=="private, no-store"
