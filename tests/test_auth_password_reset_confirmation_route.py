from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User,Token
from pyweb.accounts import AccountAction
from pyweb.security import BrowserSession
from pyweb.auth_password_reset_confirmation_route import reset_router
def test_reset():
    db=Database("sqlite://")
    for model in (User,Token,BrowserSession,AccountAction):model.__table__.create(db.engine)
    auth=Auth(db)
    with db.transaction() as s:uid=User.create(s,email="reset@example.org",password_hash=auth.hasher.hash("previous password")).id
    token=auth.accounts.issue(uid,"reset-password")
    app=FastAPI()
    app.include_router(reset_router(auth))
    c=TestClient(app)
    payload={"token":token,"password":"new long passphrase"}
    assert c.post("/auth/password/reset",json=payload).status_code==200
    assert c.post("/auth/password/reset",json=payload).status_code==400
    with db.transaction() as s:assert auth.hasher.verify(s.get(User,uid).password_hash,payload["password"])
