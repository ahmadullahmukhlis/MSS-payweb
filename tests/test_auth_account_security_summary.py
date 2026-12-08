from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.accounts import AccountState
from pyweb.social import SocialIdentity
from pyweb.auth_account_security_summary import security_summary_router
def test_summary():
    db=Database("sqlite://")
    for model in (User,AccountState,SocialIdentity):model.__table__.create(db.engine)
    auth=Auth(db)
    with db.transaction() as s:
        uid=User.create(s,email="summary@example.org",password_hash="test").id
        s.add(AccountState(user_id=uid,verified=1))
    app=FastAPI()
    app.include_router(security_summary_router(auth))
    c=TestClient(app)
    assert c.get("/auth/security/summary").status_code==401
    app.dependency_overrides[auth.current_user]=lambda:{"id":uid}
    assert c.get("/auth/security/summary").json()=={"email_verified":True,"mfa_enabled":False,"social_providers":[]}
