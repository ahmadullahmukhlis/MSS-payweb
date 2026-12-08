from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.accounts import AccountAction
from pyweb.auth_password_recovery_request_api import recovery_router
def test_recovery():
    db=Database("sqlite://")
    for model in (User,AccountAction):model.__table__.create(db.engine)
    auth=Auth(db)
    with db.transaction() as s:User.create(s,email="known@example.org",password_hash="test")
    sent=[]
    app=FastAPI()
    app.include_router(recovery_router(auth,lambda *args:sent.append(args)))
    c=TestClient(app)
    a=c.post("/auth/password/forgot",json={"email":"known@example.org"})
    b=c.post("/auth/password/forgot",json={"email":"missing@example.org"})
    assert a.status_code==b.status_code==202 and a.json()==b.json()
    assert len(sent)==1
