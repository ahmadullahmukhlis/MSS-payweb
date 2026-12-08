from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.accounts import AccountState
from pyweb.auth_browser_session_security_summary import session_status_router
def test_status():
    db=Database("sqlite://")
    for model in (User,AccountState):model.__table__.create(db.engine)
    auth=Auth(db)
    with db.transaction() as s:
        uid=User.create(s,email="session@example.org",password_hash="test").id
        s.add(AccountState(user_id=uid,verified=1))
    app=FastAPI()
    app.include_router(session_status_router(auth))
    app.dependency_overrides[auth.sessions.current]=lambda:uid
    assert TestClient(app).get("/auth/session/security").json()=={"email_verified":True,"mfa_enabled":False}
