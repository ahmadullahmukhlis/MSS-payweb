from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.accounts import AccountAction,AccountState
from pyweb.auth_account_verification_confirmation_api import verification_router
def test_verify():
    db=Database("sqlite://")
    for model in (User,AccountAction,AccountState):model.__table__.create(db.engine)
    auth=Auth(db)
    with db.transaction() as s:uid=User.create(s,email="a@example.org",password_hash="test").id
    token=auth.accounts.issue(uid,"verify-email")
    app=FastAPI()
    app.include_router(verification_router(auth))
    c=TestClient(app)
    assert c.post("/auth/email/verify",json={"token":token}).status_code==200
    assert c.post("/auth/email/verify",json={"token":token}).status_code==400
