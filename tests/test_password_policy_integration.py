import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth,User,Token
from pyweb.accounts import AccountState,AccountAction
from pyweb.security import BrowserSession
from pyweb.recovery import RecoveryCode
from pyweb.auth_password_input_policy import PasswordPolicy
from pyweb.password_policy_config import password_policy_from_env
from pyweb.fortify_install import install_fortify
from pyweb.password_recovery import password_recovery_router

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"policy.db"))
    for model in (User,Token,AccountState,AccountAction,BrowserSession,RecoveryCode):model.__table__.create(db.engine)
    auth=Auth(db,secure_cookies=False,spa_sessions=True,password_policy=PasswordPolicy(min_length=18,max_bytes=512),password_blocklist=lambda p:p=="blocked-password-123")
    with db.transaction() as s:s.add(User(id=1,email="legacy@example.test",password_hash=auth.hasher.hash("old-password")))
    app=FastAPI();app.include_router(auth.router);install_fortify(app,auth,recent_key=b"k"*32)
    app.include_router(password_recovery_router(auth))
    yield auth,app
    db.dispose()

def test_env_policy():
    assert password_policy_from_env({}).min_length==12
    assert password_policy_from_env({"PYWEB_PASSWORD_MIN_LENGTH":"20","PYWEB_PASSWORD_MAX_BYTES":"512"})==PasswordPolicy(20,512)
    for env in ({"PYWEB_PASSWORD_MIN_LENGTH":"11"},{"PYWEB_PASSWORD_MIN_LENGTH":"bad"},{"PYWEB_PASSWORD_MAX_BYTES":"1"}):
        with pytest.raises(ValueError):password_policy_from_env(env)

def test_registration_and_legacy_login(setup):
    auth,app=setup
    with TestClient(app) as c:
        assert c.get("/auth/password/requirements").json()=={"minimum_characters":18,"maximum_characters":256,"maximum_utf8_bytes":512}
        for password in ("short-password","blocked-password-123","🙂"*130):
            data={"email":"new@example.test","password":password}
            assert c.post("/auth/register",json=data).status_code==422
            assert c.post("/auth/session/register",json=data).status_code==422
        assert c.post("/auth/login",json={"email":"legacy@example.test","password":"old-password"}).status_code==200
        assert c.post("/auth/register",json={"email":"new@example.test","password":"strong-new-password-123"}).status_code==201

def test_reset_rejection_preserves_action(setup):
    auth,app=setup
    token=auth.accounts.issue(1,"reset-password")
    with TestClient(app) as c:
        weak={"token":token,"password":"short-password"}
        assert c.post("/auth/password/reset",json=weak).status_code==422
        assert c.post("/api/account/password/reset",json={**weak,"password_confirmation":weak["password"]}).status_code==422
        assert auth.accounts.action_pending(1,"reset-password")
        strong="strong-replacement-password"
        assert c.post("/api/account/password/reset",json={"token":token,"password":strong,"password_confirmation":strong}).status_code==200
        assert not auth.accounts.action_pending(1,"reset-password")

def test_change_policy_and_credential_revocation(setup):
    auth,app=setup
    with TestClient(app) as c:
        login=c.post("/auth/login",json={"email":"legacy@example.test","password":"old-password"})
        h={"Authorization":"Bearer "+login.json()["access_token"]}
        data={"password":"old-password","new_password":"short-password","password_confirmation":"short-password"}
        assert c.post("/api/account/password/change",headers=h,json=data).status_code==422
        assert c.get("/auth/me",headers=h).status_code==200
        data.update(new_password="strong-change-password",password_confirmation="strong-change-password")
        assert c.post("/api/account/password/change",headers=h,json=data).status_code==200
        assert c.get("/auth/me",headers=h).status_code==401
