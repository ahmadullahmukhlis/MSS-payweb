import time
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User,Token
from pyweb.accounts import AccountState,AccountAction
from pyweb.security import Encryption,BrowserSession
from pyweb.recovery import RecoveryCode
from pyweb.fortify_install import install_fortify
from pyweb.account_security_api import install_account_security

PASSWORD="original-password-123"
EMAIL="owner@example.test"
START="/auth/mfa/enroll/start"
FINISH="/auth/mfa/enroll/confirm"
class Allow:
    def allow(self,key):return True

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"mfa.db"))
    for model in (User,Token,AccountState,AccountAction,BrowserSession,RecoveryCode):model.__table__.create(db.engine)
    auth=Auth(db,encryption=Encryption([Encryption.key()]),secure_cookies=False)
    auth.limiter=Allow();auth.account_limiter=Allow()
    app=FastAPI();app.include_router(auth.router)
    install_fortify(app,auth,recent_key=b"k"*32,limiter=Allow(),account_limiter=Allow())
    install_account_security(app,auth)
    with TestClient(app) as c:
        token=c.post("/auth/register",json={"email":EMAIL,"password":PASSWORD}).json()["access_token"]
        yield c,auth,{"Authorization":"Bearer "+token}
    db.dispose()

def start(c,h):
    response=c.post(START,headers=h,json={"password":PASSWORD})
    assert response.status_code==200,response.text
    return response.json()

def finish(c,auth,h,data,password=PASSWORD):
    return c.post(FINISH,headers=h,json={"password":password,"otp":auth.accounts.code(data["secret"],int(time.time())//30),"enrollment_token":data["enrollment_token"]})

def test_latest_enrollment_and_completion(setup):
    c,auth,h=setup
    old=start(c,h);new=start(c,h)
    assert auth.accounts.action_counts(1)["mfa-enroll"]==1
    assert finish(c,auth,h,old).status_code==400
    result=finish(c,auth,h,new)
    assert result.status_code==200,result.text
    assert result.json()["recovery_codes"] and result.json()["reauthenticate"]
    assert auth.accounts.action_counts(1)["mfa-enroll"]==0
    assert c.get("/auth/me",headers=h).status_code==401

def test_cancel_pending_enrollment(setup):
    c,auth,h=setup
    data=start(c,h)
    proof=c.post("/api/account/password/confirm",headers=h,json={"password":PASSWORD}).json()["confirmation_token"]
    result=c.post("/api/account/security/actions/cancel",headers={**h,"X-Recent-Auth":proof},json={"purposes":["mfa-enroll"],"confirmed":True})
    assert result.json()=={"cancelled":1}
    assert finish(c,auth,h,data).status_code==400
    assert not auth.accounts.mfa_enabled(1)

def test_invalid_password_keeps_pending_action(setup):
    c,auth,h=setup;data=start(c,h)
    assert finish(c,auth,h,data,password="wrong-password-123").status_code==401
    assert auth.accounts.action_pending(1,"mfa-enroll")
    assert finish(c,auth,h,data).status_code==200

def test_password_reset_invalidates_enrollment(setup):
    c,auth,h=setup;data=start(c,h)
    action=auth.accounts.issue(1,"reset-password")
    auth.accounts.reset_password(action,"replacement-password-123")
    assert not auth.accounts.action_pending(1,"mfa-enroll")
    token=c.post("/auth/login",json={"email":EMAIL,"password":"replacement-password-123"}).json()["access_token"]
    assert finish(c,auth,{"Authorization":"Bearer "+token},data,password="replacement-password-123").status_code==400
